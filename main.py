import numpy as np
from manim import *


config.background_color = BLACK
config.frame_width = 9
config.frame_height = 16

# Low-resolution portrait output for the demo. Detail images are sampled at the
# same dimensions, so each zoom refresh has enough pixels for this video.
config.pixel_width = 1080
config.pixel_height = 1920


X_BOUNDS = (-2.25, 0.75)
Y_BOUNDS = (-1.5, 1.5)


def make_mandelbrot(
    width=900,
    height=900,
    max_iter=100,
    x_bounds=X_BOUNDS,
    y_bounds=Y_BOUNDS,
):
    """Create an RGB Mandelbrot image for the requested complex-plane window."""
    x = np.linspace(*x_bounds, width)
    y = np.linspace(y_bounds[1], y_bounds[0], height)
    c = x[None, :] + 1j * y[:, None]

    z = np.zeros_like(c)
    escaped = np.zeros(c.shape, dtype=bool)
    iterations = np.zeros(c.shape, dtype=np.uint16)

    for i in range(max_iter):
        active = ~escaped
        z[active] = z[active] ** 2 + c[active]
        newly_escaped = active & (np.abs(z) > 2)
        iterations[newly_escaped] = i + 1
        escaped |= newly_escaped

    t = iterations.astype(float) / max_iter
    image = np.zeros((height, width, 3), dtype=np.uint8)
    image[..., 0] = (255 * t).astype(np.uint8)
    image[..., 1] = (255 * np.sqrt(t)).astype(np.uint8)
    image[..., 2] = (255 * (1 - t)).astype(np.uint8)
    image[~escaped] = 0

    return image


def complex_to_image_point(c, image):
    """Map c to the scaled original image's scene position."""
    image_scale = image.height / (Y_BOUNDS[1] - Y_BOUNDS[0])
    image_center = image.get_center()
    complex_center = complex(
        sum(X_BOUNDS) / 2,
        sum(Y_BOUNDS) / 2,
    )
    return image_center + np.array(
        [
            (c.real - complex_center.real) * image_scale,
            (c.imag - complex_center.imag) * image_scale,
            0,
        ]
    )


def camera_complex_bounds(frame, reference_image):
    """Return the complex-plane window currently visible through the camera."""
    image_scale = reference_image.height / (Y_BOUNDS[1] - Y_BOUNDS[0])
    scene_center = frame.get_center() - reference_image.get_center()
    complex_center = complex(
        sum(X_BOUNDS) / 2 + scene_center[0] / image_scale,
        sum(Y_BOUNDS) / 2 + scene_center[1] / image_scale,
    )
    half_width = frame.width / (2 * image_scale)
    half_height = frame.height / (2 * image_scale)
    return (
        (complex_center.real - half_width, complex_center.real + half_width),
        (complex_center.imag - half_height, complex_center.imag + half_height),
    )


class MandelbrotScene(MovingCameraScene):
    def construct(self):
        # Keep the palette stable between the overview and the return zoom.
        return_max_iter = 180
        # A 2048-square overview is sharper than the original 900-square image.
        image = ImageMobject(
            make_mandelbrot(
                width=2048,
                height=2048,
                max_iter=return_max_iter,
            )
        )
        image.scale_to_fit_height(config.frame_height)
        self.add(image)
        overview_image = image
        initial_camera_center = self.camera.frame.get_center().copy()
        initial_camera_width = self.camera.frame.width
        self.wait(1)
        reference_image = image
        visible_image = image

        # A single bitmap cannot stay sharp at deep zoom, so refresh it with a
        # new image of the camera's current complex-plane window at each step.
        # Cairo's pixel-coordinate conversion overflows at 1e-10 here, so 1e-8
        # is the deepest stable scale tested for this demo renderer.
        focus = complex(-0.743643887, 0.136895)
        camera_focus = complex_to_image_point(focus, reference_image)

        zoom_steps = 18
        final_scale = 1e-8
        scale_per_step = final_scale ** (1 / zoom_steps)
        total_zoom_time = 15
        total_zoom_frames = round(total_zoom_time * config.frame_rate)
        frames_per_step, extra_frames = divmod(total_zoom_frames, zoom_steps)

        for step in range(1, zoom_steps + 1):
            step_frames = frames_per_step + (step <= extra_frames)

            # Linear camera moves total exactly 15 seconds and reach 1e-8.
            self.play(
                self.camera.frame.animate.scale(scale_per_step).move_to(
                    camera_focus
                ),
                run_time=step_frames / config.frame_rate,
                rate_func=linear,
            )

            # Re-render the newly visible window instead of enlarging the old
            # pixels. The image is matched to the low-quality video resolution.
            x_bounds, y_bounds = camera_complex_bounds(
                self.camera.frame,
                reference_image,
            )
            max_iter = 100 + step * 120
            detail_image = ImageMobject(
                make_mandelbrot(
                    width=config.pixel_width,
                    height=config.pixel_height,
                    max_iter=max_iter,
                    x_bounds=x_bounds,
                    y_bounds=y_bounds,
                )
            )
            detail_image.scale(
                self.camera.frame.height / detail_image.height
            )
            detail_image.move_to(self.camera.frame.get_center())

            self.remove(visible_image)
            self.add(detail_image)
            visible_image = detail_image

        self.wait(1)
        self.remove(visible_image)

        return_steps = 18
        return_scale = (
            initial_camera_width / self.camera.frame.width
        ) ** (1 / return_steps)
        return_focus = self.camera.frame.get_center().copy()

        for step in range(1, return_steps + 1):
            target_frame = self.camera.frame.copy()
            target_frame.scale(return_scale)

            # Keep the branch centered until the widening frame can include
            # the original view, then pan back over the final four steps.
            center_progress = min(max((step - 14) / 4, 0), 1)
            target_center = return_focus + (
                initial_camera_center - return_focus
            ) * center_progress
            target_frame.move_to(target_center)

            x_bounds, y_bounds = camera_complex_bounds(
                target_frame,
                reference_image,
            )
            return_image = ImageMobject(
                make_mandelbrot(
                    width=config.pixel_width,
                    height=config.pixel_height,
                    max_iter=return_max_iter,
                    x_bounds=x_bounds,
                    y_bounds=y_bounds,
                )
            )
            return_image.scale(target_frame.height / return_image.height)
            return_image.move_to(target_center)
            self.add(return_image)

            self.play(
                self.camera.frame.animate.scale(return_scale).move_to(
                    target_center
                ),
                run_time=4.5 / return_steps,
                rate_func=linear,
            )
            self.remove(visible_image)
            visible_image = return_image

        self.remove(visible_image)
        self.add(overview_image)
        self.wait(1)

# Render a low-quality demo from the repository root:
# uv run manim -ql --fps 10 --renderer=cairo \
#   "Mandelbrot Sets/main.py" MandelbrotScene

class Topic_Title(Scene):
    def construct(self):
        Topic = Tex(r"$\mathbb{M}$andelbrot $\mathbb{S}$et").to_edge(UP).set_color_by_gradient(BLUE,BLUE).scale(1.5)
        Iteration = Tex(r"$z_{n+1} = z_n+c$").next_to(Topic, DOWN).set_color(BLUE).scale(1.2).shift(DOWN*0.5)
        c = Tex(r"$c = 0.3 + 0.4i$").next_to(Iteration,DOWN).scale(0.7).set_color(BLUE)
        self.add(Topic,Iteration,c)