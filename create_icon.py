"""
Script to create a new voice input icon in Kiro blue colors.
"""
from PIL import Image, ImageDraw

def create_voice_icon():
    """Create a modern voice input icon."""
    size = 256
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    
    # Kiro blue color
    kiro_blue = (37, 99, 235, 255)  # #2563EB
    kiro_light_blue = (96, 165, 250, 255)  # Lighter shade
    white = (255, 255, 255, 255)
    
    # Draw microphone body (rounded rectangle)
    mic_width = 80
    mic_height = 120
    mic_x = (size - mic_width) // 2
    mic_y = 40
    
    # Microphone capsule (top rounded part)
    draw.rounded_rectangle(
        [mic_x, mic_y, mic_x + mic_width, mic_y + mic_height],
        radius=40,
        fill=kiro_blue,
        outline=None
    )
    
    # Microphone stand (bottom part)
    stand_width = 60
    stand_x = (size - stand_width) // 2
    stand_y = mic_y + mic_height
    
    # Curved stand
    draw.arc(
        [stand_x, stand_y - 20, stand_x + stand_width, stand_y + 40],
        start=0,
        end=180,
        fill=kiro_blue,
        width=12
    )
    
    # Vertical line down
    center_x = size // 2
    draw.line(
        [center_x, stand_y + 20, center_x, stand_y + 50],
        fill=kiro_blue,
        width=12
    )
    
    # Base line
    base_width = 50
    draw.line(
        [center_x - base_width // 2, stand_y + 50, center_x + base_width // 2, stand_y + 50],
        fill=kiro_blue,
        width=12
    )
    
    # Save as ICO with multiple sizes
    img.save('voiceicon.ico', format='ICO', sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)])
    print("New icon created: voiceicon.ico")
    
    # Also save as PNG for preview
    img.save('voiceicon_preview.png', format='PNG')
    print("Preview created: voiceicon_preview.png")

if __name__ == "__main__":
    create_voice_icon()
