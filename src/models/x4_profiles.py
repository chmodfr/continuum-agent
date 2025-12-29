"""X4 Export Profiles - Based on cr2xt"""
from typing import Dict
from src.models.schemas import X4Profile

# Default profiles (from cr2xt xtexportprofile.cpp)
X4_PROFILES: Dict[str, X4Profile] = {
    "x4_fast": X4Profile(
        name="X4 (480x800) fast (1-bit)",
        width=480,
        height=800,
        bpp=1,
        dither_mode="floyd_steinberg",
        threshold=0.50,
        error_diffusion=0.70,
        gamma=1.00,
        serpentine=True,
        font_family="serif",
        font_size=20
    ),
    "x4_quality": X4Profile(
        name="X4 (480x800) quality (2-bit)",
        width=480,
        height=800,
        bpp=2,
        dither_mode="floyd_steinberg",
        threshold=0.50,
        error_diffusion=0.70,
        gamma=1.00,
        serpentine=True,
        font_family="serif",
        font_size=20
    ),
    "x3_fast": X4Profile(
        name="X3 (528x792) fast (1-bit)",
        width=528,
        height=792,
        bpp=1,
        dither_mode="floyd_steinberg",
        threshold=0.50,
        error_diffusion=0.70,
        gamma=1.00,
        serpentine=True,
        font_family="serif",
        font_size=20
    ),
}

# Font families (from cr2xt fontfamiliesdialog.ui)
FONT_FAMILIES = {
    "serif": "FreeSerif",
    "sans-serif": "FreeSans", 
    "monospace": "FreeMono",
    "cursive": "FreeSerif",  # fallback
    "fantasy": "FreeSans",   # fallback
}

# Available font sizes
FONT_SIZES = [14, 16, 18, 20, 22, 24, 26, 28, 32]

def get_profile(name: str) -> X4Profile:
    """Get profile by name, returns default if not found"""
    return X4_PROFILES.get(name, X4_PROFILES["x4_fast"])

def list_profiles() -> list:
    """List all available profiles"""
    return [{"id": k, "name": v.name} for k, v in X4_PROFILES.items()]
