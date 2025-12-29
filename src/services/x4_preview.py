"""X4 Preview - Generates preview images for X4 e-reader"""
import io
from pathlib import Path
from typing import Optional, Tuple
from PIL import Image, ImageDraw, ImageFont, ImageFilter

from src.models.schemas import X4Profile
from src.models.x4_profiles import FONT_FAMILIES
from src.config import settings

class X4Preview:
    """Generates preview images simulating X4 e-reader display"""
    
    def __init__(self, profile: X4Profile = None):
        self.profile = profile or X4Profile()
        self.font = self._load_font()
    
    def _load_font(self) -> ImageFont.FreeTypeFont:
        """Load font for rendering"""
        font_name = FONT_FAMILIES.get(self.profile.font_family, "FreeSerif")
        
        # Try to find font in fonts directory
        font_paths = [
            settings.fonts_dir / f"{font_name}.ttf",
            settings.fonts_dir / f"{font_name}.otf",
            Path(f"/usr/share/fonts/truetype/freefont/{font_name}.ttf"),
        ]
        
        for font_path in font_paths:
            if font_path.exists():
                return ImageFont.truetype(str(font_path), self.profile.font_size)
        
        # Fallback to default
        try:
            return ImageFont.truetype("DejaVuSans.ttf", self.profile.font_size)
        except:
            return ImageFont.load_default()
    
    def _apply_dithering(self, image: Image.Image) -> Image.Image:
        """Apply Floyd-Steinberg dithering"""
        if self.profile.bpp == 1:
            # 1-bit: pure black and white
            return image.convert('1')
        else:
            # 2-bit: 4 levels of gray
            # Quantize to 4 colors
            return image.quantize(colors=4, method=Image.Quantize.MEDIANCUT).convert('L')
    
    def render_page(
        self,
        text: str,
        page_number: int = 0,
        total_pages: int = 1
    ) -> Image.Image:
        """
        Render a page of text as it would appear on X4.
        
        Args:
            text: Text content to render
            page_number: Current page number
            total_pages: Total number of pages
        
        Returns:
            PIL Image
        """
        # Create grayscale image
        img = Image.new('L', (self.profile.width, self.profile.height), color=255)
        draw = ImageDraw.Draw(img)
        
        # Margins
        margin_x = 20
        margin_y = 30
        line_spacing = int(self.profile.font_size * 1.5)
        
        # Available width for text
        text_width = self.profile.width - (2 * margin_x)
        
        # Word wrap and draw text
        y = margin_y
        words = text.split()
        current_line = []
        
        for word in words:
            test_line = ' '.join(current_line + [word])
            bbox = draw.textbbox((0, 0), test_line, font=self.font)
            line_width = bbox[2] - bbox[0]
            
            if line_width <= text_width:
                current_line.append(word)
            else:
                # Draw current line
                if current_line:
                    line_text = ' '.join(current_line)
                    draw.text((margin_x, y), line_text, fill=0, font=self.font)
                    y += line_spacing
                current_line = [word]
            
            # Check if we've exceeded page height
            if y > self.profile.height - margin_y - 30:
                break
        
        # Draw remaining line
        if current_line:
            line_text = ' '.join(current_line)
            draw.text((margin_x, y), line_text, fill=0, font=self.font)
        
        # Draw page number at bottom
        page_text = f"{page_number + 1} / {total_pages}"
        bbox = draw.textbbox((0, 0), page_text, font=self.font)
        page_width = bbox[2] - bbox[0]
        draw.text(
            (self.profile.width - margin_x - page_width, self.profile.height - 25),
            page_text,
            fill=128,
            font=self.font
        )
        
        # Apply dithering
        if self.profile.dither_mode == "floyd_steinberg":
            img = self._apply_dithering(img)
        
        return img
    
    def render_to_bytes(
        self,
        text: str,
        page_number: int = 0,
        total_pages: int = 1,
        format: str = "PNG"
    ) -> bytes:
        """Render page and return as bytes"""
        img = self.render_page(text, page_number, total_pages)
        buffer = io.BytesIO()
        img.save(buffer, format=format)
        return buffer.getvalue()
    
    def save_preview(
        self,
        text: str,
        output_path: Path,
        page_number: int = 0,
        total_pages: int = 1
    ):
        """Render and save preview image"""
        img = self.render_page(text, page_number, total_pages)
        img.save(output_path)


def create_preview(profile: X4Profile = None) -> X4Preview:
    """Factory function to create X4Preview instance"""
    return X4Preview(profile)
