FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY hermes_discord_bridge.py .

CMD ["python", "hermes_discord_bridge.py"]
