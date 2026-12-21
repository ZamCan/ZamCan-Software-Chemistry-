import importlib.util
import io
import math
from unittest import TestCase, mock, skipUnless
import wave

from zcm import perception_device as device
from scm.perception import perceive

HAS_NUMPY=importlib.util.find_spec("numpy") is not None
HAS_IMAGE=HAS_NUMPY and importlib.util.find_spec("PIL") is not None


class ConsentTests(TestCase):
    def test_device_never_opened_without_consent_or_in_exam(self):
        with mock.patch.object(device,"_camera_sdk") as sdk:
            with self.assertRaises(PermissionError):
                device.capture_camera(mode="professional",consent=False)
            with self.assertRaises(ValueError):
                device.capture_camera(mode="exam_practice",consent=True)
            sdk.assert_not_called()
        with mock.patch.object(device,"_audio_sdk") as sdk:
            with self.assertRaises(PermissionError):
                device.capture_audio(mode="professional",consent=False)
            with self.assertRaises(ValueError):
                device.capture_audio(mode="exam_practice",consent=True)
            sdk.assert_not_called()

    def test_local_device_indices_only(self):
        with mock.patch.object(device,"_camera_sdk") as sdk:
            for index in ("https://example.invalid/video",True,-1,100):
                with self.assertRaises(ValueError):
                    device.capture_camera(mode="professional",consent=True,device_index=index)
            sdk.assert_not_called()

    def test_audio_bounds(self):
        with mock.patch.object(device,"_audio_sdk") as sdk:
            with self.assertRaises(ValueError):
                device.capture_audio(mode="learning",consent=True,seconds=20)
            sdk.assert_not_called()


@skipUnless(HAS_IMAGE,"optional image dependencies not installed")
class CameraAdapterTests(TestCase):
    def test_mock_frame_and_release(self):
        import numpy as np
        cap=mock.Mock()
        cap.isOpened.return_value=True
        cap.read.return_value=(True,np.full((10,12,3),[0,0,255],dtype=np.uint8))
        sdk=mock.Mock()
        sdk.VideoCapture.return_value=cap
        with mock.patch.object(device,"_camera_sdk",return_value=sdk):
            out=device.capture_camera(mode="professional",consent=True)
        self.assertFalse(out["calibrated"])
        sdk.VideoCapture.assert_called_once_with(0)
        cap.release.assert_called_once()
        r=perceive("image_colour",{"image_base64":out["image_base64"],"roi":[0,0,12,10]},mode="professional")
        self.assertEqual(r["appearance"],"red")

    def test_release_on_failed_frame(self):
        cap=mock.Mock()
        cap.isOpened.return_value=True
        cap.read.return_value=(False,None)
        sdk=mock.Mock()
        sdk.VideoCapture.return_value=cap
        with mock.patch.object(device,"_camera_sdk",return_value=sdk):
            with self.assertRaises(RuntimeError): device.capture_camera(mode="professional",consent=True)
        cap.release.assert_called_once()


@skipUnless(HAS_NUMPY,"optional NumPy not installed")
class AudioAdapterTests(TestCase):
    def make_stream(self,overflow=False):
        import numpy as np
        stream=mock.Mock()
        stream.samplerate=8000
        stream.read.return_value=(.5*np.sin(math.tau*440*np.arange(8000)/8000).reshape(-1,1),overflow)
        sdk=mock.Mock()
        context=sdk.InputStream.return_value=mock.MagicMock()
        context.__enter__.return_value=stream
        return sdk,context

    def test_mock_audio_and_close(self):
        sdk,ctx=self.make_stream()
        with mock.patch.object(device,"_audio_sdk",return_value=sdk):
            out=device.capture_audio(mode="professional",consent=True,sample_rate_hz=8000)
        ctx.__exit__.assert_called_once()
        r=perceive("acoustic",{k:out[k] for k in ("samples","sample_rate_hz")},mode="professional")
        self.assertEqual(r["dominant_frequency_hz"],440)

    def test_overflow_rejected_and_close(self):
        sdk,ctx=self.make_stream(overflow=True)
        with mock.patch.object(device,"_audio_sdk",return_value=sdk):
            with self.assertRaises(RuntimeError): device.capture_audio(mode="professional",consent=True,sample_rate_hz=8000)
        ctx.__exit__.assert_called_once()

    def test_pcm_wav_real_encoding(self):
        import numpy as np
        buf=io.BytesIO()
        with wave.open(buf,"wb") as writer:
            writer.setnchannels(1);writer.setsampwidth(2);writer.setframerate(8000)
            writer.writeframes((16000*np.sin(math.tau*660*np.arange(8000)/8000)).astype("<i2").tobytes())
        self.assertEqual(device.analyze_pcm_wav(buf.getvalue(),mode="learning")["dominant_frequency_hz"],660)
        with self.assertRaises(ValueError): device.analyze_pcm_wav(buf.getvalue()[:-4],mode="learning")
        with self.assertRaises(ValueError): device.analyze_pcm_wav(buf.getvalue(),mode="exam_practice")
