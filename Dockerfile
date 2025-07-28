FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY barbershop_direction.mp4 .

COPY bot.py .

CMD ["python", "bot.py"]
