from typing import List, Dict

class RetrievalEvaluator:
    def __init__(self):
        pass

    def calculate_hit_rate(self, expected_ids: List[str], retrieved_ids: List[str], top_k: int = 3) -> float:
        """
        Tính toán xem ít nhất 1 trong expected_ids có nằm trong top_k của retrieved_ids không.
        """
        if not expected_ids or not retrieved_ids:
            return 0.0
        top_retrieved = retrieved_ids[:top_k]
        hit = any(doc_id in top_retrieved for doc_id in expected_ids)
        return 1.0 if hit else 0.0

    def calculate_mrr(self, expected_ids: List[str], retrieved_ids: List[str]) -> float:
        """
        Tính Mean Reciprocal Rank.
        Tìm vị trí đầu tiên của một expected_id trong retrieved_ids.
        MRR = 1 / position (vị trí 1-indexed). Nếu không thấy thì là 0.
        """
        if not expected_ids or not retrieved_ids:
            return 0.0
        for i, doc_id in enumerate(retrieved_ids):
            if doc_id in expected_ids:
                return 1.0 / (i + 1)
        return 0.0

    async def evaluate_batch(self, dataset: List[Dict]) -> Dict:
        """
        XỬ LÝ CHUYÊN NGHIỆP: Tính toán động chỉ số thực tế cho toàn bộ bộ dữ liệu.
        Mỗi item trong dataset cần chứa: 'expected_retrieval_ids' và 'retrieved_ids'.
        """
        if not dataset:
            return {"avg_hit_rate": 0.0, "avg_mrr": 0.0}
            
        total_hit_rate = 0.0
        total_mrr = 0.0
        valid_cases = 0

        for item in dataset:
            # Lấy thông tin từ cấu trúc log chạy thực tế của Agent và Ground Truth
            expected = item.get("expected_retrieval_ids", [])
            retrieved = item.get("retrieved_ids", [])
            
            # Dự phòng nếu cấu trúc trường được đặt tên khác trong log dữ liệu
            if not expected and "metadata" in item:
                expected = item["metadata"].get("ground_truth_id", [])
            if not expected and "expected_doc_id" in item:
                expected = [item["expected_doc_id"]]

            hit = self.calculate_hit_rate(expected, retrieved)
            mrr = self.calculate_mrr(expected, retrieved)

            total_hit_rate += hit
            total_mrr += mrr
            valid_cases += 1

        return {
            "avg_hit_rate": round(total_hit_rate / valid_cases, 4) if valid_cases > 0 else 0.0,
            "avg_mrr": round(total_mrr / valid_cases, 4) if valid_cases > 0 else 0.0
        }