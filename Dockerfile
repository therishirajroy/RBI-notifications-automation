FROM public.ecr.aws/lambda/python:3.12

COPY main.py  .
COPY requirements.txt .

ENV GEMINI_API_KEY=AIzaSyAADVQgIjmZ1gWj_rrIOE8ED3y0W3IiUfs
ENV API_KEY=doeLcSCa1vQ5mojv0ULcOvsh7hgB-xYefNCTmvYbDDmAdPaiLWq

RUN pip install -r requirements.txt

COPY main.py  .

CMD ["main.lambda_handler"]

