from dotenv import load_dotenv   #(it is a function from python-dotenv library ) for loading variables from .env file
import os         #(it is python module which works for Os related tasks it is used for reading .env files via getenv function) for accessing environment variables 
load_dotenv() #call this function to load the variables from .env file 

gemini_key = os.getenv("GEMINI_API_KEY")
groq_key=os.getenv("GROQ_API_KEY")
print("Gemini Key Granted?",bool(gemini_key))
print("Groq Key Granted?",bool(groq_key))
