import cv2
import av

from aiohttp import web
from aiortc import RTCPeerConnection, RTCSessionDescription, VideoStreamTrack

pcs = set()

# =====================================================
# CAMERA
# =====================================================

class CameraTrack(VideoStreamTrack):

    def __init__(self):
        super().__init__()

        self.cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)

        if not self.cap.isOpened():
            raise RuntimeError("Cannot open camera")

    async def recv(self):

        pts, time_base = await self.next_timestamp()

        ret, frame = self.cap.read()

        if not ret:
            raise RuntimeError("Failed to read frame")

        frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

        video_frame = av.VideoFrame.from_ndarray(
            frame,
            format="rgb24"
        )

        video_frame.pts = pts
        video_frame.time_base = time_base

        return video_frame


HTML = """
<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<title>WebRTC Camera Stream</title>
</head>
<body>

<h2>Live Camera Stream</h2>

<video id="video" autoplay playsinline controls></video>

<script>

const pc = new RTCPeerConnection();

pc.ontrack = (event) => {
    document.getElementById("video").srcObject =
        event.streams[0];
};

async function start() {

    pc.addTransceiver("video", {
        direction: "recvonly"
    });

    const offer = await pc.createOffer();

    await pc.setLocalDescription(offer);

    const response = await fetch("/offer", {
        method: "POST",
        headers: {
            "Content-Type": "application/json"
        },
        body: JSON.stringify({
            sdp: pc.localDescription.sdp,
            type: pc.localDescription.type
        })
    });

    const answer = await response.json();

    await pc.setRemoteDescription(answer);

    console.log("Connected");
}

start();

</script>

</body>
</html>
"""

# =====================================================
# ROUTES
# =====================================================

async def index(request):
    return web.Response(
        text=HTML,
        content_type="text/html"
    )

async def offer(request):

    params = await request.json()

    offer = RTCSessionDescription(
        sdp=params["sdp"],
        type=params["type"]
    )

    pc = RTCPeerConnection()

    pcs.add(pc)

    print("New Client Connected")

    @pc.on("connectionstatechange")
    async def on_connectionstatechange():

        print(
            "Connection State:",
            pc.connectionState
        )

        if pc.connectionState in [
            "failed",
            "closed",
            "disconnected"
        ]:
            await pc.close()
            pcs.discard(pc)

    camera = CameraTrack()

    pc.addTrack(camera)

    await pc.setRemoteDescription(offer)

    answer = await pc.createAnswer()

    await pc.setLocalDescription(answer)

    return web.json_response(
        {
            "sdp": pc.localDescription.sdp,
            "type": pc.localDescription.type
        }
    )

# =====================================================
# MAIN
# =====================================================

app = web.Application()

app.router.add_get("/", index)
app.router.add_post("/offer", offer)

if __name__ == "__main__":

    print()
    print("Open Browser:")
    print("http://localhost:8080")
    print()
    
    web.run_app(
        app,
        host="192.168.68.109",
        port=8080
    )