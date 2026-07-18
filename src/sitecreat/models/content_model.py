"""standardcontent模型

为 blog/products/solutions/news 定义统一的content schema. 
每content有base字段 + 特有字段, 支撑 CRUD operation和template渲染. 
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional
import yaml


@dataclass
class ContentModel:
    """content模型基"""
    id: str = ""
    slug: str = ""
    title: str = ""
    description: str = ""
    content: str = ""
    category: str = "general"
    tags: list = field(default_factory=list)
    status: str = "draft"  # draft / published / scheduled / archived
    published_date: str = ""
    updated_date: str = ""
    related_items: list = field(default_factory=list)
    metadata: dict = field(default_factory=dict)

    @classmethod
    def from_yaml(cls, filepath: str) -> "ContentModel":
        """从 YAML fileload"""
        with open(filepath, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}
        return cls(**{k: v for k, v in data.items() if k in cls.__annotations__})

    def to_yaml(self, filepath: str = None) -> str:
        """save为 YAML"""
        data = self.to_dict()
        if filepath:
            with open(filepath, "w", encoding="utf-8") as f:
                yaml.dump(data, f, allow_unicode=True, default_flow_style=False, sort_keys=False)
        return yaml.dump(data, allow_unicode=True, default_flow_style=False, sort_keys=False)

    def to_dict(self) -> dict:
        """转为字典"""
        return {
            "id": self.id,
            "slug": self.slug,
            "title": self.title,
            "description": self.description,
            "content": self.content,
            "category": self.category,
            "tags": self.tags,
            "status": self.status,
            "published_date": self.published_date,
            "updated_date": self.updated_date,
            "related_items": self.related_items,
            "metadata": self.metadata,
        }

    def add_related(self, item_type: str, item_id: str, label: str = ""):
        """add关联content"""
        item = {"type": item_type, "id": item_id}
        if label:
            item["label"] = label
        if item not in self.related_items:
            self.related_items.append(item)

    def remove_related(self, item_type: str, item_id: str):
        """remove关联"""
        self.related_items = [
            r for r in self.related_items
            if not (r.get("type") == item_type and r.get("id") == item_id)
        ]


@dataclass
class ProductContent(ContentModel):
    """productcontent模型"""
    specs: dict = field(default_factory=dict)
    datasheet_url: str = ""
    certifications: list = field(default_factory=list)
    model_number: str = ""
    features: list = field(default_factory=list)
    images: list = field(default_factory=list)

    def to_dict(self) -> dict:
        d = super().to_dict()
        d.update({
            "specs": self.specs,
            "datasheet_url": self.datasheet_url,
            "certifications": self.certifications,
            "model_number": self.model_number,
            "features": self.features,
            "images": self.images,
        })
        return d


@dataclass
class BlogContent(ContentModel):
    """blogcontent模型"""
    author: str = ""
    author_avatar: str = ""
    read_time: str = ""
    featured_image: str = ""
    series: str = ""

    def to_dict(self) -> dict:
        d = super().to_dict()
        d.update({
            "author": self.author,
            "author_avatar": self.author_avatar,
            "read_time": self.read_time,
            "featured_image": self.featured_image,
            "series": self.series,
        })
        return d


@dataclass
class SolutionContent(ContentModel):
    """解决方案content模型"""
    industry: str = ""
    applications: list = field(default_factory=list)
    case_studies: list = field(default_factory=list)
    related_products: list = field(default_factory=list)
    hero_image: str = ""

    def to_dict(self) -> dict:
        d = super().to_dict()
        d.update({
            "industry": self.industry,
            "applications": self.applications,
            "case_studies": self.case_studies,
            "related_products": self.related_products,
            "hero_image": self.hero_image,
        })
        return d


@dataclass
class NewsContent(ContentModel):
    """闻content模型"""
    source: str = ""
    event_date: str = ""
    press_release: bool = False
    location: str = ""
    hero_image: str = ""

    def to_dict(self) -> dict:
        d = super().to_dict()
        d.update({
            "source": self.source,
            "event_date": self.event_date,
            "press_release": self.press_release,
            "location": self.location,
            "hero_image": self.hero_image,
        })
        return d


# type映射
CONTENT_TYPES = {
    "product": ProductContent,
    "blog": BlogContent,
    "solution": SolutionContent,
    "news": NewsContent,
    "page": ContentModel,
}

# typedirectory名的映射
TYPE_TO_DIR = {
    "product": "products",
    "blog": "blogs",
    "solution": "solutions",
    "news": "news",
    "page": "pages",
}

# directory名type的映射
DIR_TO_TYPE = {
    "products": "product",
    "blog": "blog",
    "blogs": "blog",
    "solutions": "solution",
    "news": "news",
    "pages": "page",
}
