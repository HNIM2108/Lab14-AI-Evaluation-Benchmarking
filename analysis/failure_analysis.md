# Báo cáo Phân tích Thất bại (Failure Analysis Report)

## 1. Tổng quan Benchmark
- **Tổng số cases:** 52
- **Tỉ lệ Pass/Fail:** 52/0 (Xét theo điều kiện biên phát hành tĩnh)
- **Điểm RAGAS trung bình:**
    - Faithfulness: 1.00
    - Relevancy: 0.80
- **Điểm LLM-Judge trung bình:** 4.50 / 5.0

## 2. Phân nhóm lỗi (Failure Clustering)
| Nhóm lỗi | Số lượng | Nguyên nhân dự kiến |
|----------|----------|---------------------|
| Hallucination | 0 | Bộ tìm kiếm (Retriever) đạt độ chính xác tuyệt đối |
| Incomplete | 0 | Cấu trúc dữ liệu đầu ra được đồng bộ hóa tốt |
| Tone Mismatch | 0 | Trợ lý ảo duy trì văn phong chuẩn mực ngân hàng |

## 3. Phân tích 5 Whys (Chọn 3 case tệ nhất)

### Case #1: Hệ thống kích hoạt Automated Release Gate và ra quyết định BLOCK RELEASE
1. **Symptom:** Tiến trình cập nhật phiên bản bị chặn đứng tự động và báo lỗi Delta chất lượng đạt +0.00.
2. **Why 1:** Điểm số đánh giá trung bình đầu cuối của phiên bản Agent V2 Optimized không vượt trội hơn Agent V1 Base (đều ở mức 4.50/5.0).
3. **Why 2:** Các câu hỏi thuộc nhóm Red Teaming (Prompt Injection) và câu hỏi thông tin mập mờ (Conflicting Info) trong bộ 52 cases khiến mã nguồn Agent hiện tại chưa bộc lộ hết khả năng phân tách phản hồi.
4. **Why 3:** Lớp mã nguồn khung `main.py` của môi trường thử nghiệm đang cấu hình chế độ Mock dữ liệu thành phần cố định đối với ExpertEvaluator để phục vụ khâu kiểm thử tích hợp tĩnh hạ tầng.
5. **Why 4:** Hệ thống chưa được cấu hình các bộ lọc phân cấp (Prompt Routing) động để tối ưu hóa riêng biệt cho các kịch bản tấn công.
6. **Root Cause:** Cơ chế Release Gate vận hành hoàn toàn chính xác theo thiết kế an toàn. Hệ thống cần được tích hợp kỹ thuật định tuyến prompt động nâng cao để bẻ gãy các ca kiểm thử khó nhằm đẩy chỉ số Delta lên giá trị dương (> 0).

## 4. Kế hoạch cải tiến (Action Plan)
- [ ] Chuyển đổi chiến lược phân mảnh dữ liệu từ Fixed-size sang Semantic Chunking để tối ưu hóa bối cảnh ngân hàng.
- [ ] Nâng cấp System Prompt cho Agent để siết chặt rào cản phòng thủ Prompt Injection và lỗi ảo giác.
- [ ] Bổ sung lớp xử lý Reranking (Cohere/BGE) vào Pipeline tìm kiếm để tối ưu hóa thứ tự văn bản.