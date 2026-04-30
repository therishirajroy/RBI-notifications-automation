import json
import io
from dotenv import load_dotenv
import cloudscraper
import fitz
from langchain.agents import create_agent
from langchain.chat_models import init_chat_model
from langchain.tools import tool
import os
import traceback
from pydantic import Field, BaseModel
load_dotenv()

@tool("parse_pdf_from_url",description="Downloads a PDF from a URL and converts it to plain text format. Use this when the user provides a PDF link.")
def parse_pdf_from_url(pdf_url: str, write_images: bool = False) -> dict:
    try:
        scraper = cloudscraper.create_scraper()
        response = scraper.get(pdf_url, timeout=30)
        response.raise_for_status()

        pdf_stream = io.BytesIO(response.content)
        pdf_doc = fitz.open(stream=pdf_stream, filetype="pdf")
        
        text = ""
        for page in pdf_doc:
            text += page.get_text()
        
        pdf_doc.close()

        return {
            "status": "success",
            "text_content": text,
            "message": "Success"
        }
        
    except Exception as e:
        return {
            "status": "error1",
            "text_content": "",
            "message": str(e)
        }

def run_pdf_agent(user_prompt: str, pdf_link: str, system_prompt: str = None, GEMINI_API_KEY: str = None):
    """Run Gemini agent with PDF parsing capability."""
    try:
        model = init_chat_model(
            'gemini-2.5-flash',
            model_provider = 'google_genai',
            temperature = 0.5,
            api_key = GEMINI_API_KEY
        )


        agent1 = create_agent(
            model=model,
            tools=[parse_pdf_from_url],
            response_format=EmailResponse
        )

        response = agent1.invoke({"messages":
                                  [{"role":"system", "content": system_prompt},
                                  {"role": "user", "content": [
                                      {"type": "text", "text": user_prompt},
                                      {"type": "file", "url": pdf_link}]
                                      }]
                                  })
        return response["structured_response"]
    
    except Exception as e:
        raise Exception(f"Failed to initialize chat model: {str(e)}")
        

class EmailResponse(BaseModel):
    subject: str = Field(description="The subject of the email")
    body: str = Field(description="The body content of the email")


def lambda_handler(event, context=None):
    """Main Lambda handler - directly processes API Gateway events."""

    """
    Sample format of request:

    var requestData = {
    user_prompt: "Generate an email summarizing the content of the PDF. Mention all the specific details and key points.",
    pdf_link: pdfURL,
    system_prompt: "You are a Risk Department employee with expertise in finance. Create concise and informative emails based on PDF content.",
    };

    var options = {
    'method': 'post',
    'headers': {
      'Authorization': 'Bearer ' + apiKey,
      'Content-Type': 'application/json'
    },
    // In Apps Script, use 'payload' instead of 'body'
    'payload': JSON.stringify(requestData),
    // muteHttpExceptions allows you to read the error body if the status != 200
    'muteHttpExceptions': true 
  `};

    **Terminal command**:
    curl.exe -XPOST "http://localhost:8080/2015-03-31/functions/function/invocations" -d '{\"method\": \"post\",\"headers\": {\"Authorization\": \"Bearer doeLcSCa1vQ5mojv0ULcOvsh7hgB-xYefNCTmvYbDDmAdPaiLWq\",\"Content-Type\": \"application/json\"},\"payload\": \"{user_prompt: \"Generate an email summarizing the content of the PDF. Mention all the specific details and key points.\",pdf_link: https://rbidocs.rbi.org.in/rdocs/notification/PDFs/NT1668608B65943A84A6AB149066C619DBF6E.PDF,system_prompt: \"You are a Risk Department employee with expertise in finance. Create concise and informative emails based on PDF content.\",}\"}'
    """
    
    print(f"Received event: {json.dumps(event, indent=2)}")

    API_KEY = os.environ.get('API_KEY', 'secret-api-key')
    GEMINI_API_KEY = os.environ.get('GEMINI_API_KEY')
    print(GEMINI_API_KEY)
    if not GEMINI_API_KEY:
        print("WARNING: GEMINI_API_KEY not set!")
    else:
        print(f"GEMINI_API_KEY is set")
    print(f"API_KEY for authentication: {API_KEY}")
    
    try:
        # Extract Authorization header
        auth_header = None
        if 'headers' in event:
            auth_header = event['headers'].get('Authorization') or event['headers'].get('authorization')
        
        # Validate API key
        if not auth_header:
            return {
                'statusCode': 401,
                'headers': {'Content-Type': 'application/json'},
                'body': json.dumps({
                    "error": "Missing API key",
                    "message": "Please provide an API key in the Authorization header"
                })
            }
        
        if auth_header.startswith('Bearer '):
            provided_key = auth_header[7:]
        else:
            provided_key = auth_header
        
        if provided_key != API_KEY:
            return {
                'statusCode': 403,
                'headers': {'Content-Type': 'application/json'},
                'body': json.dumps({
                    "error": "Invalid API key",
                    "message": "The provided API key is not valid"
                })
            }
        
        # Get request body
        body = event.get('body', '{}')
        if isinstance(body, str):
            data = json.loads(body)
        else:
            data = body
        
        print(f"Request data: {data}")
        
        if not data:
            return {
                'statusCode': 400,
                'headers': {'Content-Type': 'application/json'},
                'body': json.dumps({"error": "No JSON data provided"})
            }
        
        user_prompt = data.get('user_prompt')
        system_prompt = data.get('system_prompt', None)
        pdf_link = data.get('pdf_link')
        
        if not user_prompt:
            return {
                'statusCode': 400,
                'headers': {'Content-Type': 'application/json'},
                'body': json.dumps({"error": "user_prompt is required"})
            }
        
        print("Running PDF agent...")
        result = run_pdf_agent(
            user_prompt=user_prompt,
            pdf_link=pdf_link,
            system_prompt=system_prompt,
            GEMINI_API_KEY=GEMINI_API_KEY
        )
        
        print(f"Agent result: {result}...")
        
        return {
            'statusCode': 200,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*'
            },
            'body': json.dumps({
                "status": "success",
                "email_response":{
                    "subject": result.subject,
                    "body": result.body
                }
            })
        }
        
    except json.JSONDecodeError:
        return {
            'statusCode': 400,
            'headers': {'Content-Type': 'application/json'},
            'body': json.dumps({"error": "Invalid JSON in request body"})
        }
    except Exception as e:
        print(f"ERROR: {str(e)}")
        traceback.print_exc()
        return {
            'statusCode': 500,
            'headers': {'Content-Type': 'application/json'},
            'body': json.dumps({
                "status": "error",
                "message": str(e),
                "type": type(e).__name__
            })
        }
