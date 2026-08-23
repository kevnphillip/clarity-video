import unittest

from clarity_engine import PROFILES, build_ffmpeg_command, video_filter


class ProfileTests(unittest.TestCase):
    def test_expected_profiles_exist(self):
        self.assertEqual(set(PROFILES), {"whatsapp-safe", "whatsapp-max", "instagram"})

    def test_safe_hd_dimensions_and_bitrate(self):
        profile = PROFILES["whatsapp-safe"]
        self.assertEqual((profile.width, profile.height), (720, 1280))
        self.assertEqual(profile.maxrate, "4200k")
        self.assertEqual(profile.sharpen, 0.0)

    def test_whatsapp_max_has_no_artificial_sharpening(self):
        self.assertNotIn("unsharp", video_filter("whatsapp-max"))

    def test_instagram_is_1080_vertical(self):
        profile = PROFILES["instagram"]
        self.assertEqual((profile.width, profile.height), (1080, 1920))

    def test_hdr_filter_tone_maps_to_bt709(self):
        value = video_filter("whatsapp-safe", "smpte2084")
        self.assertIn("tonemap=tonemap=hable", value)
        self.assertIn("p=bt709", value)

    def test_command_uses_compatible_output(self):
        command = build_ffmpeg_command("input.mov", "output.mp4", "whatsapp-safe")
        joined = " ".join(command)
        self.assertIn("libx264", command)
        self.assertIn("yuv420p", command)
        self.assertIn("+faststart", command)
        self.assertIn("scale=720:1280", joined)


if __name__ == "__main__":
    unittest.main()
