"""
Simple overlay using Tkinter with rounded corners and pulsing circle.
"""
import threading
import tkinter as tk
from tkinter import Canvas


class VoiceOverlay:
    """Simple overlay window using Tkinter."""
    
    def __init__(self):
        self.root = None
        self.canvas = None
        self.visible = False
        self.state = "recording"  # "recording" or "transcribing"
        self._lock = threading.Lock()
        self._audio_level = 0.0  # Audio level from 0.0 to 1.0
        self._animation_running = False
        self._dots_count = 0  # For animated dots (0, 1, 2, 3)
        
    def show_overlay(self):
        """Show overlay window."""
        with self._lock:
            if self.visible:
                return
            
            self.visible = True
            self.state = "recording"
            thread = threading.Thread(target=self._create_window, daemon=True)
            thread.start()
    
    def hide_overlay(self):
        """Hide overlay window - thread-safe."""
        with self._lock:
            if not self.visible:
                return
            
            self.visible = False
            self._animation_running = False
            if self.root:
                try:
                    self.root.after(0, self._destroy_window)
                except Exception:
                    pass
    
    def hide_overlay_threadsafe(self):
        """Alias for hide_overlay - already thread-safe."""
        self.hide_overlay()
    
    def set_level(self, level):
        """Set audio level (0.0 to 1.0) - controls circle size."""
        self._audio_level = max(0.0, min(1.0, level))
    
    def set_state_transcribing(self):
        """Switch to transcribing state - changes color to dark green."""
        self.state = "transcribing"
        self._active_dot = 0  # Which dot is currently pulsing (0-4)
        self._dots_frame_counter = 0
        if self.root and self.canvas:
            try:
                self.root.after(0, self._update_color)
            except Exception:
                pass
    
    def _create_window(self):
        """Create and show window."""
        try:
            self.root = tk.Tk()
            
            # Window properties
            self.root.overrideredirect(True)  # No title bar
            self.root.attributes('-topmost', True)  # Always on top
            self.root.attributes('-alpha', 0.95)  # Slightly transparent
            
            # Try to make window transparent (Windows)
            try:
                self.root.wm_attributes('-transparentcolor', 'black')
            except:
                pass
            
            # Size and position
            width = 144  # +20% from 120
            height = 40  # -20% from 50
            
            # Get screen dimensions
            screen_width = self.root.winfo_screenwidth()
            screen_height = self.root.winfo_screenheight()
            
            # Center bottom
            x = (screen_width - width) // 2
            y = screen_height - height - 80
            
            self.root.geometry(f'{width}x{height}+{x}+{y}')
            self.root.configure(bg='black')
            
            # Create canvas for drawing
            self.canvas = Canvas(
                self.root,
                width=width,
                height=height,
                bg='black',
                highlightthickness=0
            )
            self.canvas.pack()
            
            # CRITICAL: Apply no-focus styles AFTER window is fully created
            # This must happen after pack() so the window is realized
            self.root.update_idletasks()  # Force window creation
            
            try:
                # Windows-specific: make window a tool window that doesn't steal focus
                import ctypes
                hwnd = self.root.winfo_id()
                GWL_EXSTYLE = -20
                WS_EX_NOACTIVATE = 0x08000000
                WS_EX_TOOLWINDOW = 0x00000080
                WS_EX_TRANSPARENT = 0x00000020
                style = ctypes.windll.user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
                new_style = style | WS_EX_NOACTIVATE | WS_EX_TOOLWINDOW | WS_EX_TRANSPARENT
                ctypes.windll.user32.SetWindowLongW(hwnd, GWL_EXSTYLE, new_style)
                
                # Force window to update with new styles
                SWP_NOMOVE = 0x0002
                SWP_NOSIZE = 0x0001
                SWP_NOZORDER = 0x0004
                SWP_FRAMECHANGED = 0x0020
                ctypes.windll.user32.SetWindowPos(
                    hwnd, 0, 0, 0, 0, 0,
                    SWP_NOMOVE | SWP_NOSIZE | SWP_NOZORDER | SWP_FRAMECHANGED
                )
                
                print(f"[DEBUG] Overlay window styles applied: hwnd={hwnd}")
            except Exception as e:
                print(f"Could not set no-activate style: {e}")
            
            # Draw initial state
            self._draw_overlay()
            
            # Start animation
            self._animation_running = True
            self._animate()
            
            # Start main loop
            self.root.mainloop()
            
        except Exception as e:
            print(f"Overlay error: {e}")
        finally:
            self.visible = False
            self._animation_running = False
            self.root = None
            self.canvas = None
    
    def _draw_overlay(self):
        """Draw the overlay with rounded rectangle and pulsing circle."""
        if not self.canvas:
            return
        
        try:
            self.canvas.delete("all")
            
            width = 144
            height = 40
            radius = 20  # Rounded corners radius (half of height for pill shape)
            
            # Kiro colors - blue gradient background (static, doesn't change)
            # Using Kiro's signature blue color
            bg_color = "#2563EB"  # Kiro blue
            
            # Draw rounded rectangle (pill shape) with solid color
            self._draw_rounded_rectangle(
                5, 5, width - 5, height - 5,
                radius, bg_color
            )
            
            # Draw pulsing white circle or 5 pulsing dots
            if self.state == "recording":
                # Circle size based on audio level during recording
                circle_x = width // 2
                circle_y = height // 2
                base_radius = 3
                # Very sensitive: boost level by 5x and larger range
                boosted_level = min(1.0, self._audio_level * 5.0)
                pulse_radius = base_radius + int(boosted_level * 20)
                
                self.canvas.create_oval(
                    circle_x - pulse_radius,
                    circle_y - pulse_radius,
                    circle_x + pulse_radius,
                    circle_y + pulse_radius,
                    fill='white',
                    outline=''
                )
            else:
                # 5 dots in center, one pulsing at a time during transcribing
                center_x = width // 2
                center_y = height // 2
                
                # Spacing between dots
                dot_spacing = 12
                base_radius = 1.75  # Smaller dots (in 2 times smaller)
                pulse_radius = 3  # Pulsing dot size (in 2 times smaller)
                
                # Calculate starting X position for 5 dots centered
                total_width = 4 * dot_spacing  # 4 gaps between 5 dots
                start_x = center_x - total_width // 2
                
                # Draw 5 dots
                for i in range(5):
                    dot_x = start_x + i * dot_spacing
                    dot_y = center_y
                    
                    # Active dot is bigger
                    if i == self._active_dot:
                        radius = pulse_radius
                    else:
                        radius = base_radius
                    
                    self.canvas.create_oval(
                        dot_x - radius,
                        dot_y - radius,
                        dot_x + radius,
                        dot_y + radius,
                        fill='white',
                        outline=''
                    )
            
        except Exception as e:
            print(f"Draw error: {e}")
    
    def _draw_rounded_rectangle(self, x1, y1, x2, y2, radius, fill):
        """Draw a rounded rectangle on canvas."""
        try:
            # Draw the rounded rectangle using arcs and lines
            points = [
                x1 + radius, y1,
                x2 - radius, y1,
                x2, y1,
                x2, y1 + radius,
                x2, y2 - radius,
                x2, y2,
                x2 - radius, y2,
                x1 + radius, y2,
                x1, y2,
                x1, y2 - radius,
                x1, y1 + radius,
                x1, y1
            ]
            
            self.canvas.create_polygon(points, fill=fill, outline='', smooth=True)
            
        except Exception as e:
            print(f"Rounded rectangle error: {e}")
    
    def _draw_rounded_rectangle(self, x1, y1, x2, y2, radius, fill):
        """Draw a rounded rectangle on canvas."""
        try:
            # Draw the rounded rectangle using arcs and lines
            points = [
                x1 + radius, y1,
                x2 - radius, y1,
                x2, y1,
                x2, y1 + radius,
                x2, y2 - radius,
                x2, y2,
                x2 - radius, y2,
                x1 + radius, y2,
                x1, y2,
                x1, y2 - radius,
                x1, y1 + radius,
                x1, y1
            ]
            
            self.canvas.create_polygon(points, fill=fill, outline='', smooth=True)
            
        except Exception as e:
            print(f"Rounded rectangle error: {e}")
    
    def _animate(self):
        """Animate the circle based on audio level or dots."""
        if not self._animation_running or not self.root:
            return
        
        try:
            # Update dots animation for transcribing state
            if self.state == "transcribing":
                # Cycle through 5 dots: 0 -> 1 -> 2 -> 3 -> 4 -> 0
                # Update every 8 frames (~130ms at 60fps)
                if hasattr(self, '_dots_frame_counter'):
                    self._dots_frame_counter += 1
                    if self._dots_frame_counter >= 8:
                        self._dots_frame_counter = 0
                        self._active_dot = (self._active_dot + 1) % 5
                else:
                    self._dots_frame_counter = 0
                    self._active_dot = 0
            
            # Redraw with current state
            self._draw_overlay()
            
            # Schedule next frame (60 FPS)
            self.root.after(16, self._animate)
            
        except Exception as e:
            print(f"Animation error: {e}")
    
    def _update_color(self):
        """Update overlay color when state changes."""
        self._draw_overlay()
    
    def _destroy_window(self):
        """Destroy window (called from Tkinter thread)."""
        try:
            if self.root:
                self.root.quit()
                self.root.destroy()
                self.root = None
                self.canvas = None
        except Exception:
            pass


# Global app instance (for compatibility)
_app_instance = None


def create_overlay_app():
    """Create overlay - returns (None, overlay) for compatibility."""
    global _app_instance
    overlay = VoiceOverlay()
    return None, overlay


def get_app():
    """Get app instance - returns None (no Qt app)."""
    return _app_instance
