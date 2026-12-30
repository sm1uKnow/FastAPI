from fastapi import FastAPI, Path, HTTPException, Query
from fastapi.responses import JSONResponse
import json
from pydantic import BaseModel, Field, field_validator, computed_field
from typing import Optional, Annotated, Literal


app = FastAPI()

class Patient(BaseModel):
  id : Annotated[str, Field(description="Id of the patient", examples=['P001', 'P002'])]
  name : str
  city : str
  age : Annotated[int, Field(gt = 0, lt = 120, description="Age of the patient")]
  gender : Annotated[Literal['male', 'female', 'other'], Field(..., description='Gender of the patient form given options')]
  height : Annotated[float, Field(..., gt = 0, description="Height must be in meters.", examples=['1.75', '1.56'])]
  weight : Annotated[float, Field(..., gt = 0, description="Weight should be in Kg")]

  #transformation
  @field_validator('name', mode='after')
  @classmethod
  def cap_name(cls,value):
    return value.upper()

  @computed_field
  @property
  def bmi(self) -> float:
    bmi = round(self.weight/(self.height**2),2)
    return bmi

  @computed_field
  @property
  def verdict(self) ->str:
    if self.bmi < 18.5:
      return 'underweight'
    elif self.bmi < 25:
      return 'Healthy' 
    elif self.bmi < 30:
      return 'Overweight' 
    else:
      return 'Obese' 


class PatientUpdate(BaseModel):
  name : Annotated[Optional[str], Field(default = None)]
  city : Annotated[Optional[str], Field(default = None)]
  age : Annotated[Optional[int], Field(default = None, gt = 0, lt = 120)]
  gender : Annotated[Optional[Literal['male', 'female']], Field(default = None)]
  height : Annotated[Optional[float], Field(default = None, gt = 0)]
  weight : Annotated[Optional[float], Field(default = None, gt = 0)]

################       utility functions : START   ##################


#helper function for loading data
def load_data():
  with open('patients.json', 'r') as f:
    data = json.load(f)

  return data

#helper function for saving data

def save_data(data):
  with open('patients.json', 'w') as f:
    json.dump(data,f)


#################       utility functions : END    ####################
@app.get("/")
def hello():
  return {"message" : "Patient record management API"}

@app.get("/about")
def about():
  return {"message" : "Manages patient data"}

@app.get("/view")
def view():
  data = load_data()
  return data

@app.get("/patient/{patient_id}")
def view_patient(patient_id : str = Path(..., description= "Id of the patient in the DB", examples= "P001")):
  data = load_data()

  if patient_id in data:
    return data[patient_id]
  raise HTTPException(status_code=404, detail= "Patient not found")

@app.get("/sort")
def sort_patient(sort_by : str = Query(...,description= "Select from height, weight, and bmi"), 
                 order : str = Query('asc', description= "Select from asc or desc")):

  valid_fields = ['height', 'weight', 'bmi']
  if sort_by not in valid_fields:
    raise HTTPException(status_code = 400, detail= f'Invalid data select from {valid_fields}')
  
  if order not in ['asc', 'desc']:
    raise HTTPException(status_code = 400, detail= 'Invalid data select from asc or desc') 

  data = load_data()
  sort_order= True if order == 'desc' else False
  sorted_order = sorted(data.values(), key= lambda x : x.get(sort_by, 0), reverse = sort_order)

  return sorted_order


@app.post('/create')
def insert_data(patient : Patient):

  #load existing data
  data = load_data()

  #check if already exists
  if patient.id in data:
    raise HTTPException(status_code = 400,detail ='Patient Already Exists')

  #add new patient to the data
  data[patient.id] = patient.model_dump(exclude={'id'})

  #save it into json
  save_data(data)

  return JSONResponse(status_code= 201, content = {'message' : 'Patient created Successfully'})


@app.put('/edit/{patient_id}')
def edit_info(patient_id : str, patient : PatientUpdate):
  #load data
  data = load_data()

  if patient_id not in data:
    raise HTTPException(status_code= 404, detail= 'Patient Not Found')
  
  existing_info = data[patient_id]
  #convert patient (pydantic object) to dictionary
  updating_info = patient.model_dump(exclude_unset= True)

  for key, value in updating_info.items():
    existing_info[key] = value

  #since bmi and verdict might change, and computed_field is in Patient class, we will make a 
  #pydantic object of patient class using existing_info = {name,city, age...}
  #but id is missing and Patient class need that so add id in it  -> create pydantic object -> will get updated bmi and verdict

  existing_info['id'] = patient_id
  pydantic_obj = Patient(**existing_info)  #pydantic objetc of type : Patient

  #pydantic object to dictionary
  existing_info = pydantic_obj.model_dump(exclude='id')

  #store in data
  data[patient_id] = existing_info

  save_data(data)

  return JSONResponse(status_code = 200, content = 'Patient updated')


@app.delete('/delete/{patient_id}')
def delete_data(patient_id : str):
  data = load_data()

  if patient_id not in data:
    raise HTTPException(status_code= 404, detail='Data not found')

  try:
    del data[patient_id]
    save_data(data)
    return JSONResponse(status_code = 200, content= 'Patient Deleted')
  except Exception as e:
    return JSONResponse(status_code = 500, content = str(e))
