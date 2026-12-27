ALL-IN-ONE VIDEO DOWNLOADER — FIXED DEPLOYMENT PACKAGE

Included: app.py, index.html, requirements.txt, Procfile, render.yaml.

EASIEST DEPLOYMENT (RENDER):
1. Upload all files in this folder to a GitHub repository.
2. In Render, choose New > Blueprint and connect that repository.
3. Render reads render.yaml and builds the Python web service.
4. Open the generated Render URL. Test its /health page; it should show status: ok.

NETLIFY + RENDER (SEPARATE):
Netlify cannot run Python/Flask. Deploy app.py, requirements.txt and Procfile to Render.
Then edit index.html: set API_BASE to your Render URL (without a trailing slash),
for example const API_BASE = "https://your-service.onrender.com"; and deploy index.html to Netlify.

LOCAL TEST:
Install Python 3.10+ and FFmpeg, run: pip install -r requirements.txt
Then run: python app.py and open http://127.0.0.1:5000

IMPORTANT:
FFmpeg is needed for MP3 conversion and merging separate HD audio/video streams.
The included Render recipe does not install FFmpeg automatically; add it to the server
image/environment if you need those features. Free hosting can sleep or have resource
limits. yt-dlp platform support may change over time. Download only content you own
or are authorized to download and follow platform terms and copyright rules.
