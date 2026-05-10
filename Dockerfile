FROM public.ecr.aws/lambda/python:3.12

COPY main.py  .
COPY requirements.txt .

ENV GEMINI_API_KEY=your_gemini_api_key
ENV API_KEY=your_api_key

RUN pip install -r requirements.txt

COPY main.py  .

CMD ["main.lambda_handler"]

