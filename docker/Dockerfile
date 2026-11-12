# BẢN NHÁP — đổi base image theo Docker guideline chính thức của BTC (RTX 5090 cần CUDA >= 12.8).
# Bản hiện tại chỉ dùng CPU (luật + SQLite) nên chạy được với python slim.
# Build: cd D:\\workspacezalo  ->  docker build -f docker/Dockerfile -t datamate:v7 .
# Chay thu: docker run --rm -v <thu_muc_de>:/data:ro -v <thu_muc_ket_qua>:/result datamate:v7
FROM python:3.11-slim
WORKDIR /app
# 01/11/2026: ghim dung ban openpyxl dang chay tren may dev (3.1.5); code da kiem parse duoc voi Python 3.11 (tools/s14_docker_check.py)
RUN pip install --no-cache-dir openpyxl==3.1.5
COPY datamate/ datamate/
COPY pipeline/ pipeline/
COPY config/ config/
COPY docker/predict.sh /app/predict.sh
# bo CR neu file bi git/Windows doi sang CRLF (bash se loi "pipefail\\r")
RUN sed -i "s/\\r$//" /app/predict.sh && mkdir -p logs && chmod +x /app/predict.sh
# Khi thêm Qwen: COPY weights vào image (vd /app/models/Qwen3-4B) vì lúc chấm KHÔNG có mạng.
CMD ["bash", "/app/predict.sh"]
