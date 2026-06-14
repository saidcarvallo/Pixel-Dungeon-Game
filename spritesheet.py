import pygame


class SpriteSheet:
	def __init__(self, filename):
		self.sheet = pygame.image.load(filename).convert_alpha()

	def get_image(self, x, y, w, h):
		image = pygame.Surface((w, h), pygame.SRCALPHA)
		image.blit(self.sheet, (0, 0), (x, y, w, h))
		return image


def load_frames_from_sheet(path, frame_w, frame_h):
	sheet = pygame.image.load(path).convert_alpha()
	frames = []
	sheet_w = sheet.get_width()
	count = max(1, sheet_w // frame_w)
	for i in range(count):
		frame = pygame.Surface((frame_w, frame_h), pygame.SRCALPHA)
		frame.blit(sheet, (0, 0), (i * frame_w, 0, frame_w, frame_h))
		frames.append(frame)
	return frames

