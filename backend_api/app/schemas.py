from typing import Literal, Optional

from pydantic import BaseModel


class StartRequest(BaseModel):
    source: Literal["webcam", "video"]
    webcam_index: int = 0
    video_id: Optional[str] = None
    video_name: Optional[str] = None
    consent_recording: bool = False
