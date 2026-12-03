FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1
RUN pip install --no-cache-dir requests==2.32.3 urllib3==2.2.3 paho-mqtt==2.1.0
WORKDIR /app
COPY main.py idcharger.py settings.py /app/
CMD [ "python", "main.py" ]
