from fastapi import FastAPI, status
from pydantic import BaseModel

app = FastAPI()

#status codes

@app.post("/create", status_code= status.HTTP_201_CREATED)
def create_user():
  return {
    "message" : "user created"
  }

#custom response

@app.get("/get_info")
def get_info():
  return {
    "msg" : "user added",
    "status" : "success",
    "condition" : "balle balle"
  }