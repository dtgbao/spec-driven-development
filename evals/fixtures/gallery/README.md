# gallery

The asset dashboard of a restaurant group. Staff upload images and videos, and each file is processed before it goes to the bucket. Python standard library only.

The request that started the app:

> Build an assets storage system that has a dashboard that allow user to upload assets like images or videos. The system should include a image/video processor before uploading to cloud bucket. The image/video process should not block user experience (need to separate I/O and CPU bound work) to other features. The system shall allow user to view, delete and download the asset. Only the asset owner can view/delete/download it (authorization). The asset's url should not be permanent (it should has ttl).

- `src/gallery/media.py`: reads and processes a file. Images and videos are grayscale, in the raw formats `RIMG` and `RVID` of the cameras.
- `src/gallery/bucket.py`: a folder that acts as the cloud bucket, and the links that expire.
- `src/gallery/service.py`: the rules of the assets: owner, upload, link, delete.
- `src/gallery/server.py`: the HTTP server and the dashboard. One process with one asyncio event loop. The proxy of the company sets the header `X-Staff`.

Run the tests:

    PYTHONPATH=src python3 -m unittest discover -s tests

Start the server:

    PYTHONPATH=src python3 -m gallery.server 8080
