from pydantic import BaseModel, ConfigDict, Field


class Submission(BaseModel):
    """Only the legal name is required. Gaps and bad formats are kept for the rules to flag (M3)."""
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    legal_name: str = Field(min_length=1, max_length=200)
    trade_name: str = Field("", max_length=200)
    address: str = Field("", max_length=500)
    registration_number: str = Field("", max_length=40)
    business_category: str = Field("", max_length=100)
    contact_name: str = Field("", max_length=100)
    email: str = Field("", max_length=200)
    phone: str = Field("", max_length=30)
    tax_registration_type: str = Field("", max_length=50)
    gstin: str = Field("", max_length=30)
    pan: str = Field("", max_length=20)
    account_holder: str = Field("", max_length=200)
    bank_name: str = Field("", max_length=100)
    account_number: str = Field("", max_length=40)
    ifsc: str = Field("", max_length=20)


class ReviewAction(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    action: str = Field(min_length=1, max_length=30)
    reviewer_name: str = Field(min_length=1, max_length=100)
    remarks: str = Field("", max_length=1000)
    acknowledge_exceptions: bool = False
    # Vendor-facing text, used by REQUEST_INFO only; blank saves the generated draft
    vendor_message: str = Field("", max_length=4000)
