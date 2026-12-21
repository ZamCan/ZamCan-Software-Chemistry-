"""Explicit local device adapters. No background recording or MCP capture.

Hardware integration is opt-in; data stays in memory and is not automatically
stored or uploaded. A caller-controlled consent flag is not an OS permission
mechanism: the host must request real informed consent and obey OS permissions.
"""
from __future__ import annotations

import argparse
import base64
import io
import json
import wave
from scm.perception import MAX_AUDIO_SAMPLES, MAX_IMAGE_PIXELS, _numpy, number, perceive


def _authorize(mode, consent):
    if mode not in ("learning","professional"):
        raise ValueError("Device capture unavailable in this mode")
    if consent is not True:
        raise PermissionError("Explicit local capture consent required")


def _camera_sdk():
    try:
        import cv2
        return cv2
    except (ImportError,OSError) as exc:
        raise RuntimeError("Install the perception-device extra and a supported OpenCV runtime") from exc


def _audio_sdk():
    try:
        import sounddevice
        return sounddevice
    except (ImportError,OSError) as exc:
        raise RuntimeError("Install the perception-device extra and a supported PortAudio runtime") from exc


def capture_camera(*, mode, consent, device_index=0):
    """Read one local camera frame. The caller explicitly initiates capture."""
    _authorize(mode,consent)
    if type(device_index) is not int or not 0<=device_index<=15:
        raise ValueError("Local numeric camera index required")
    cv=_camera_sdk()
    np=_numpy()
    from PIL import Image
    cap=cv.VideoCapture(device_index)
    try:
        if not cap.isOpened():
            raise RuntimeError("Camera unavailable or permission denied")
        cap.set(cv.CAP_PROP_FRAME_WIDTH,640)
        cap.set(cv.CAP_PROP_FRAME_HEIGHT,480)
        ok,frame=cap.read()
        if not ok or frame is None:
            raise RuntimeError("Camera frame unavailable")
        if not isinstance(frame,np.ndarray) or frame.ndim!=3 or frame.shape[2]!=3 or frame.dtype!=np.uint8:
            raise RuntimeError("Unsupported camera pixel format")
        h,w=frame.shape[:2]
        if h*w>MAX_IMAGE_PIXELS or not h or not w:
            raise RuntimeError("Camera frame size outside scientific processing budget")
        rgb=frame[:,:,::-1].copy()
        output=io.BytesIO()
        Image.fromarray(rgb).save(output,format="PNG")
        encoded=base64.b64encode(output.getvalue()).decode("ascii")
        if len(encoded)>12_000_000:
            raise RuntimeError("Encoded camera frame exceeds input budget")
        return {"image_base64":encoded,"width":w,"height":h,
                "source":"local_camera","calibrated":False}
    finally:
        cap.release()


def capture_audio(*, mode, consent, seconds=1.0, sample_rate_hz=16000, device_index=None):
    """Read bounded mono floating-point samples, rejecting dropped data."""
    _authorize(mode,consent)
    duration=number(seconds,"duration",positive=True)
    if not .1<=duration<=5:
        raise ValueError("Audio duration must be 0.1 to 5 seconds")
    if type(sample_rate_hz) is not int or not 8000<=sample_rate_hz<=48000:
        raise ValueError("Sample rate must be integer 8000 to 48000 Hz")
    if device_index is not None and (type(device_index) is not int or not 0<=device_index<=255):
        raise ValueError("Local numeric microphone index required")
    frames=round(duration*sample_rate_hz)
    if frames>MAX_AUDIO_SAMPLES:
        raise ValueError("Audio sample budget exceeded")
    sd=_audio_sdk()
    np=_numpy()
    with sd.InputStream(samplerate=sample_rate_hz,channels=1,dtype="float32",device=device_index) as stream:
        actual_rate=number(stream.samplerate,"device sample rate",positive=True)
        if abs(actual_rate-sample_rate_hz)>0.01*sample_rate_hz:
            raise RuntimeError("Device sampling rate differs materially from the request")
        data,overflowed=stream.read(frames)
        if overflowed:
            raise RuntimeError("Microphone overflow; repeat the capture")
        if not isinstance(data,np.ndarray) or data.shape!=(frames,1):
            raise RuntimeError("Incomplete microphone samples")
        if not np.isfinite(data).all() or np.max(np.abs(data))>1:
            raise RuntimeError("Invalid normalized microphone samples")
        return {"samples":data[:,0].tolist(),"sample_rate_hz":actual_rate,
                "source":"local_microphone","calibrated":False}


def analyze_pcm_wav(data, *, mode):
    """Ingest local bytes from user-selected 16-bit mono PCM WAV, no live SDK."""
    if mode not in ("learning","professional"):
        raise ValueError("Audio analysis unavailable in this mode")
    if not isinstance(data,bytes) or len(data)>2_000_000:
        raise ValueError("Bounded WAV bytes required")
    try:
        with wave.open(io.BytesIO(data),"rb") as reader:
            channels,width,rate,n=reader.getnchannels(),reader.getsampwidth(),reader.getframerate(),reader.getnframes()
            if channels!=1 or width!=2 or reader.getcomptype()!="NONE" or not 256<=n<=MAX_AUDIO_SAMPLES:
                raise ValueError("Require bounded mono 16-bit PCM WAV")
            raw=reader.readframes(n)
            if len(raw)!=2*n:
                raise ValueError("Truncated WAV samples")
    except (wave.Error,EOFError) as exc:
        raise ValueError("Malformed PCM WAV") from exc
    np=_numpy()
    samples=(np.frombuffer(raw,dtype="<i2").astype(float)/32768).tolist()
    return perceive("acoustic",{"samples":samples,"sample_rate_hz":rate},mode=mode)


def main(argv=None):
    parser=argparse.ArgumentParser(description="Local consent-gated ZCM device measurements")
    parser.add_argument("--mode",required=True,choices=["learning","professional"])
    parser.add_argument("--consent",action="store_true",help="I explicitly consent to this single local capture")
    sub=parser.add_subparsers(dest="command",required=True)
    mic=sub.add_parser("microphone-spectrum")
    mic.add_argument("--seconds",type=float,default=1.)
    mic.add_argument("--rate",type=int,default=16000)
    mic.add_argument("--index",type=int)
    cam=sub.add_parser("camera-colour")
    cam.add_argument("--index",type=int,default=0)
    cam.add_argument("--roi",nargs=4,type=int,required=True)
    outline=sub.add_parser("camera-outline")
    outline.add_argument("--index",type=int,default=0)
    outline.add_argument("--background",nargs=3,type=int,required=True)
    args=parser.parse_args(argv)
    try:
        if args.command=="microphone-spectrum":
            data=capture_audio(mode=args.mode,consent=args.consent,seconds=args.seconds,
                               sample_rate_hz=args.rate,device_index=args.index)
            result=perceive("acoustic",{k:data[k] for k in ("samples","sample_rate_hz")},mode=args.mode)
        else:
            data=capture_camera(mode=args.mode,consent=args.consent,device_index=args.index)
            payload={"image_base64":data["image_base64"]}
            if args.command=="camera-colour":
                payload["roi"]=args.roi
                result=perceive("image_colour",payload,mode=args.mode)
            else:
                payload["background_rgb"]=args.background
                result=perceive("image_outline",payload,mode=args.mode)
        print(json.dumps(result,allow_nan=False))
    except (ValueError,TypeError,PermissionError,RuntimeError,OSError) as exc:
        parser.error(str(exc))


if __name__=="__main__":
    main()
