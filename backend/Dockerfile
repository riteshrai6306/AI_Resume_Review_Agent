FROM python:3.10-slim

WORKDIR /app

# system deps needed by PyMuPDF
RUN apt-get update && apt-get install -y \
    gcc \
    libffi-dev \
    && rm -rf /var/lib/apt/lists/*

# copy requirements first — cached layer
# only rebuilds if requirements.txt changes, not on every code change
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# download spacy model
RUN python -m spacy download en_core_web_sm

# copy app code
COPY . .

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]