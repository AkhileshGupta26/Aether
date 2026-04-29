from typing import List, Optional
from pydantic import BaseModel, Field, AliasChoices, model_validator

class DataField(BaseModel):
    name: str
    type: str

class DataModel(BaseModel):
    name: str
    fields: List[DataField]

class PageSpec(BaseModel):
    name: str
    route: str
    components: List[str]
    data_requirements: List[str]

class ApiRoute(BaseModel):
    method: str
    path: str
    description: str

class AppSpec(BaseModel):
    name: str = Field(..., validation_alias=AliasChoices('name', 'app_name'))
    description: str
    pages: List[PageSpec] = Field(default_factory=list)
    api_routes: List[ApiRoute] = Field(default_factory=list)
    data_models: List[DataModel] = Field(default_factory=list)
    tech_decisions: List[str] = Field(default_factory=list)
    file_structure: List[str] = Field(default_factory=list)
    
    @model_validator(mode='after')
    def ensure_essential_files(self) -> 'AppSpec':
        essentials = ['package.json', 'tsconfig.json', 'next.config.ts']
        for f in essentials:
            if f not in self.file_structure:
                self.file_structure.append(f)
        return self

class ImplementationStep(BaseModel):
    file_path: str
    purpose: str
    logic_summary: str
    dependencies: List[str]

class ImplementationPlan(BaseModel):
    plan: List[ImplementationStep]

class ReviewPatch(BaseModel):
    file_path: str
    updated_content: str

class ReviewOutput(BaseModel):
    patches: List[ReviewPatch]
    summary: str
    lgtm: bool

class FileUpdate(BaseModel):
    path: str
    content: str

class BatchFiles(BaseModel):
    files: List[FileUpdate]
