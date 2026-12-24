from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, field_validator


class CategoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    slug: str
    name: str


class CategoryRef(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    slug: str
    name: str


class TagOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    slug: str
    name: str


class AllergenOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    code: str
    name: str


class Photo(BaseModel):
    s480: str
    s960: str
    s1600: str
    credit: str | None


class ProductSummary(BaseModel):
    id: int
    slug: str
    name: str
    price_cents: int
    portion: str
    category: CategoryRef
    tags: list[TagOut]
    allergens: list[AllergenOut]
    photo: Photo | None
    featured: bool
    sold_out: bool


class ProductDetail(ProductSummary):
    description: str
    ingredients: str


def _clean_name(v: str) -> str:
    v = v.strip()
    if not v:
        raise ValueError("Le nom est obligatoire")
    return v


class ProductAdmin(ProductDetail):
    published: bool
    position: int
    category_id: int
    tag_ids: list[int]


class ProductIn(BaseModel):
    name: Annotated[str, Field(max_length=150)]
    description: str = ""
    price_cents: Annotated[int, Field(gt=0)]
    portion: Annotated[str, Field(max_length=60)] = ""
    ingredients: str = ""
    category_id: int
    tag_ids: list[int] = []
    allergen_codes: list[str] = []
    featured: bool = False
    published: bool = True

    _name = field_validator("name")(_clean_name)


class SoldOutIn(BaseModel):
    sold_out: bool


class ProductOrderIn(BaseModel):
    category_id: int
    product_ids: list[int]


class CategoryIn(BaseModel):
    name: Annotated[str, Field(max_length=100)]
    position: Annotated[int, Field(ge=0)] = 0

    _name = field_validator("name")(_clean_name)


class CategoryAdmin(CategoryOut):
    position: int


class TagIn(BaseModel):
    name: Annotated[str, Field(max_length=100)]

    _name = field_validator("name")(_clean_name)


class TagAdmin(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    slug: str
    name: str
