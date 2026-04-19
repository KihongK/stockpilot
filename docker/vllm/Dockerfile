# Optional legacy/post-V1 artifact: local OpenAI-compatible model server.
# The V1 happy path uses hosted OpenAI APIs and does not start this image by default.
FROM vllm/vllm-openai:latest

ENV MODEL_NAME=LGAI-EXAONE/EXAONE-3.5-7.8B-Instruct
ENV HOST=0.0.0.0
ENV PORT=8080
ENV MAX_MODEL_LEN=8192
ENV GPU_MEMORY_UTILIZATION=0.90

EXPOSE 8080

ENTRYPOINT ["sh", "-c", "python -m vllm.entrypoints.openai.api_server \
    --model $MODEL_NAME \
    --host $HOST \
    --port $PORT \
    --max-model-len $MAX_MODEL_LEN \
    --gpu-memory-utilization $GPU_MEMORY_UTILIZATION \
    --trust-remote-code"]
