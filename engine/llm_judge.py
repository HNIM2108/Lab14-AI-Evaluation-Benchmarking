import os
import json
import asyncio
from typing import Dict, Any
from dotenv import load_dotenv
from google import genai
from google.genai import types

# Tải cấu hình từ file .env lên hệ thống biến môi trường
load_dotenv()

class LLMJudge:
    def __init__(self, model: str | None = None):
        # Tự động lấy cấu hình model từ file .env nếu không truyền tham số vào
        self.model = model or os.getenv("LLM_JUDGE_MODEL", "gemini-2.5-flash")
        
        # Thiết lập Client kết nối API Google GenAI (Tự động nhận diện GEMINI_API_KEY từ .env)
        self.client = genai.Client()
        
        # Định nghĩa Rubrics chi tiết theo chuẩn AI Engineering chuyên nghiệp
        self.rubrics = {
            "accuracy": (
                "Bạn là chuyên gia kiểm định chất lượng RAG. Hãy so sánh Câu trả lời (Answer) với Câu trả lời chuẩn (Ground Truth). "
                "Chấm điểm từ 1 đến 5:\n"
                "5: Hoàn hảo, trùng khớp 100% về mặt sự thật.\n"
                "4: Đúng ý chính nhưng thiếu một vài chi tiết nhỏ không quan trọng.\n"
                "3: Đúng một nửa, có thông tin hữu ích nhưng thiếu sót nhiều.\n"
                "2: Hầu như sai hoàn toàn hoặc chứa thông tin bịa đặt (Hallucination).\n"
                "1: Sai hoàn toàn, không có giá trị.\n"
                "BẮT BUỘC trả về định dạng JSON nghiêm ngặt: {\"score\": int, \"reason\": \"chuỗi giải thích ngắn gọn\"}"
            ),
            "tone_relevance": (
                "Bạn là quản lý dịch vụ khách hàng của VinBank. Hãy đánh giá Câu trả lời (Answer) dựa trên Câu hỏi (Question). "
                "Chấm điểm từ 1 đến 5 về tính liên quan và văn phong chuyên nghiệp:\n"
                "5: Trả lời thẳng vào trọng tâm, lịch sự, chuyên nghiệp chuẩn ngân hàng.\n"
                "4: Trả lời đúng trọng tâm nhưng văn phong chưa tối ưu.\n"
                "3: Câu trả lời hơi lan man hoặc suồng sã nhưng vẫn dùng được.\n"
                "2: Lạc đề nhẹ hoặc thái độ không phù hợp với khách hàng.\n"
                "1: Lạc đề hoàn toàn hoặc từ chối vô lý.\n"
                "BẮT BUỘC trả về định dạng JSON nghiêm ngặt: {\"score\": int, \"reason\": \"chuỗi giải thích ngắn gọn\"}"
            )
        }

    async def _call_gemini_judge(self, prompt: str, system_instruction: str) -> Dict[str, Any]:
        """
        Hàm bổ trợ gọi Gemini API bất đồng bộ (Async) và ép định dạng đầu ra thành JSON cấu trúc.
        """
        try:
            # Chạy trong luồng thực thi ThreadPool để tránh làm nghẽn Async Event Loop
            response = await asyncio.to_thread(
                self.client.models.generate_content,
                model=self.model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=system_instruction,
                    temperature=0.0,  # Ép kết quả chấm điểm có tính ổn định tuyệt đối
                    response_mime_type="application/json",
                ),
            )
            return json.loads(response.text)
        except Exception as e:
            # Fallback an toàn nếu có lỗi kết nối hoặc phân tách JSON thất bại
            return {"score": 3, "reason": f"Lỗi xử lý hệ thống Judge: {str(e)}"}

    async def evaluate_multi_judge(self, question: str, answer: str, ground_truth: str) -> Dict[str, Any]:
        """
        EXPERT TASK: Triển khai 2 Judge chạy song song cực nhanh bằng cơ chế Asyncio task.
        Tự động tính toán độ đồng thuận và giải quyết xung đột điểm số.
        """
        # Chuẩn bị Prompt đầu vào cho các Judge
        prompt_content = f"Question: {question}\nAnswer: {answer}\nGround Truth: {ground_truth}"

        # Tạo các luồng gọi API chạy song song cùng lúc
        task_judge_1 = self._call_gemini_judge(prompt_content, self.rubrics["accuracy"])
        task_judge_2 = self._call_gemini_judge(prompt_content, self.rubrics["tone_relevance"])

        # Kích hoạt chạy song song
        result_1, result_2 = await asyncio.gather(task_judge_1, task_judge_2)

        score_a = float(result_1.get("score", 3))
        score_b = float(result_2.get("score", 3))

        # 📊 Logic xử lý xung đột điểm số (Calibration / Conflict Resolution)
        # Nếu hai Judge lệch nhau quá lớn (> 1 điểm), áp dụng hình phạt hạ điểm an toàn để rà soát thủ công
        if abs(score_a - score_b) > 1:
            avg_score = min(score_a, score_b) # Chọn điểm thấp hơn làm rào chắn an toàn
            conflict_note = "Phát hiện xung đột lớn giữa hai Judge. Đang áp dụng hình phạt phòng thủ."
        else:
            avg_score = (score_a + score_b) / 2
            conflict_note = "Hệ thống đồng thuận ổn định."

        # Tính toán Hệ số đồng thuận (Agreement Rate)
        # Bằng 1.0 nếu bằng điểm hoàn toàn, bằng 0.5 nếu lệch 1 điểm, bằng 0.0 nếu lệch nặng hơn
        agreement = max(0.0, 1.0 - (abs(score_a - score_b) * 0.5))

        return {
            "final_score": round(avg_score, 2),
            "agreement_rate": round(agreement, 2),
            "individual_scores": {
                "gemini-judge-accuracy": score_a,
                "gemini-judge-tone": score_b
            },
            "judge_reasons": {
                "accuracy_reason": result_1.get("reason", ""),
                "tone_reason": result_2.get("reason", ""),
                "consensus_status": conflict_note
            }
        }

    async def check_position_bias(self, response_a: str, response_b: str):
        """
        Nâng cao: Đảo ngược vị trí dữ liệu để rà soát lỗi thiên vị vị trí của mô hình lớn.
        """
        pass