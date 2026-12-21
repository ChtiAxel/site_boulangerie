from pydantic import BaseModel, ConfigDict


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
