"""Bounded, untrusted AI output. No executable operations are accepted."""

from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class OrderLine(BaseModel):
	model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
	description: str = Field(default="", max_length=250)
	option: int | None = Field(default=None, ge=1, le=20)
	quantity: float | None = Field(default=None, gt=0, le=10000)
	uom: str | None = Field(default=None, max_length=40)
	requested_rate: float | None = Field(default=None, ge=0, le=100000000)
	action: Literal["add", "set", "remove"] = "add"


class Request(BaseModel):
	model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
	intent: Literal[
		"product_enquiry",
		"price_enquiry",
		"stock_enquiry",
		"create_order",
		"modify_order",
		"confirm_order",
		"cancel_order",
		"order_status",
		"invoice_enquiry",
		"outstanding_enquiry",
		"support_request",
		"greeting",
		"unknown",
	]
	query: str = Field(default="", max_length=250)
	items: list[OrderLine] = Field(default_factory=list, max_length=20)
	delivery_date: date | None = None
	po_date: date | None = None
	po_reference: str | None = Field(default=None, max_length=140)
	document_customer: str | None = Field(default=None, max_length=140)
	instructions: str | None = Field(default=None, max_length=2000)
	reference: str | None = Field(default=None, max_length=140)
	min_price: float | None = Field(default=None, ge=0, le=100000000)
	max_price: float | None = Field(default=None, gt=0, le=100000000)
	history: Literal["none", "product", "repeat"] = "none"
	review: bool = False
	language: Literal["en", "ta", "tanglish"] | None = None
	support_category: (
		Literal[
			"Product Enquiry",
			"Delivery Enquiry",
			"Damaged Product",
			"Cancellation Request",
			"Billing Enquiry",
			"Other Enquiry",
		]
		| None
	) = None
	clarification: str | None = Field(default=None, max_length=300)
