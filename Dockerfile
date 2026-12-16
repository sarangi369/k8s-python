FROM python:3.9
WORKDIR /app
COPY requirements.txt /app
RUN apt get update -y
COPY app.py /app
RUN pip install --no-cache-dir -r requirements.txt
EXPOSE 5000
CMD ['python','app.py']
