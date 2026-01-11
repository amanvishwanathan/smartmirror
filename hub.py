import os
import random
from flask import Flask, jsonify, send_from_directory
import subprocess

app = Flask(__name__)

# --- CONFIGURATION ---
# Folder for your slideshow images (put .jpg/.png files here)
UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'uploads')
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

# --- 1. DASHBOARD HTML (OPTIMIZED FOR MIRROR 1080x1920) ---
DASHBOARD_HTML = """
<!DOCTYPE html>
<html>
<head>
    <style>
        /* --- BASE SETTINGS FOR MIRROR --- */
        body { 
            background-color: #000000;
            color: #ffffff; 
            font-family: -apple-system, BlinkMacSystemFont, "SF Pro Display", "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
            margin: 0; 
            overflow: hidden; 
            width: 1080px;
            height: 1920px;
            cursor: none; 
        }

        /* --- THE BENTO GRID LAYOUT --- */
        .container {
            display: grid;
            width: 100%;
            height: 100%;
            padding: 40px; 
            box-sizing: border-box;
            gap: 35px; 
            grid-template-columns: 1fr 1fr 1fr; 
            grid-template-rows: 380px 220px 1fr;
            grid-template-areas: 
                "clock quote weather"
                "cal   cal   weather"
                "pin   pin   slide";
        }

        /* --- TILE STYLES --- */
        .tile {
            background: rgba(20, 20, 20, 0.6); 
            backdrop-filter: blur(10px); 
            border: 2px solid rgba(255, 255, 255, 0.15); 
            border-radius: 40px;
            padding: 30px;
            display: flex;
            flex-direction: column;
            position: relative;
            overflow: hidden;
            box-shadow: 0 20px 50px rgba(0,0,0,0.5);
        }

        /* 1. CLOCK TILE */
        .area-clock { 
            grid-area: clock; 
            justify-content: center;
            align-items: center;
            background: linear-gradient(135deg, rgba(255,255,255,0.05), rgba(255,255,255,0.01));
        }
        .clock { font-size: 110px; font-weight: 700; line-height: 0.9; letter-spacing: -4px; color: #fff; }
        .date { font-size: 26px; color: #a0a0a0; margin-top: 15px; font-weight: 500; text-transform: uppercase; letter-spacing: 2px;}

        /* 2. QUOTE TILE */
        .area-quote { 
            grid-area: quote; 
            background: linear-gradient(135deg, #4834d4, #686de0); 
            justify-content: center;
            align-items: center;
            text-align: center;
            padding: 40px;
        }
        .quote-text { font-size: 28px; font-weight: 600; font-style: italic; line-height: 1.4; }
        .quote-source { font-size: 16px; margin-top: 20px; opacity: 0.8; text-transform: uppercase; letter-spacing: 2px; }

        /* 3. WEATHER TILE */
        .area-weather { 
            grid-area: weather; 
            background: rgba(46, 204, 113, 0.1);
            padding: 0;
        }
        .weather-container { display: flex; flex-direction: column; height: 100%; width: 100%; }
        
        .w-header { flex: 1; display: flex; flex-direction: column; align-items: center; justify-content: center; padding: 20px; }
        .w-icon { font-size: 130px; margin-bottom: 20px; filter: drop-shadow(0 0 20px rgba(255,255,255,0.2)); }
        .w-temp { font-size: 90px; font-weight: 800; line-height: 1; }
        .w-status { font-size: 28px; opacity: 0.9; margin-bottom: 20px; font-weight: 500; }
        
        .w-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 15px; padding: 0 30px; margin-bottom: 30px; }
        .w-item { background: rgba(255,255,255,0.05); padding: 15px; border-radius: 20px; text-align: center; }
        .w-label { font-size: 14px; opacity: 0.6; text-transform: uppercase; letter-spacing: 1px; }
        .w-val { font-size: 22px; font-weight: 600; margin-top: 5px; }

        .w-hourly { 
            background: rgba(0,0,0,0.3); 
            flex: 1.2; 
            display: flex; flex-direction: column; justify-content: space-evenly;
            padding: 20px 40px;
        }
        .h-row { display: flex; justify-content: space-between; align-items: center; font-size: 22px; border-bottom: 1px solid rgba(255,255,255,0.1); padding: 10px 0; }
        .h-row:last-child { border-bottom: none; }

        /* 4. CALENDAR TILE */
        .area-cal { 
            grid-area: cal; 
            background: rgba(255,255,255,0.03);
            justify-content: center;
        }
        .cal-grid { display: flex; justify-content: space-around; width: 100%; padding: 0 20px; }
        .day { display: flex; flex-direction: column; align-items: center; opacity: 0.5; transition: 0.3s; }
        .day.today { opacity: 1; transform: scale(1.15); }
        .day.today .day-num { color: #ff6b6b; text-shadow: 0 0 20px rgba(255, 107, 107, 0.4); }
        .day-name { font-size: 18px; margin-bottom: 10px; font-weight: 600; text-transform: uppercase; }
        .day-num { font-size: 42px; font-weight: 700; }

        /* 5. PINTEREST */
        .area-pin { 
            grid-area: pin; 
            padding: 0; background: transparent; border: none; box-shadow: none;
        }
        .pin-wrapper {
            width: 100%; height: 100%;
            border-radius: 40px; overflow: hidden; background: rgba(20,20,20,0.5); border: 2px solid rgba(255,255,255,0.1);
        }
        span[data-pin-log="embed/board"] { width: 100% !important; height: 100% !important; display: block !important; }

        /* 6. SLIDESHOW */
        .area-slide {
            grid-area: slide;
            padding: 0; 
            overflow: hidden;
            background: #000;
        }
        #slide-img {
            width: 100%; height: 100%;
            object-fit: cover; 
            opacity: 0;
            transition: opacity 1.5s ease-in-out;
        }
        .slide-active { opacity: 1 !important; }
        .no-img { display:flex; justify-content:center; align-items:center; height:100%; color:#555; font-size: 24px; text-align:center;}

    </style>
</head>
<body>
    
    <div class="container">
        
        <div class="tile area-clock">
            <div id="clock" class="clock">00:00</div>
            <div id="date" class="date">Loading...</div>
        </div>

        <div class="tile area-quote">
            <div id="quote-text" class="quote-text">Loading...</div>
            <div class="quote-source">Guru Granth Sahib</div>
        </div>

        <div class="tile area-weather">
            <div class="weather-container">
                <div class="w-header">
                    <div id="w-icon" class="w-icon">--</div>
                    <div id="w-temp" class="w-temp">--°</div>
                    <div id="w-desc" class="w-status">Loading...</div>
                </div>
                
                <div class="w-grid">
                    <div class="w-item"><div class="w-label">Wind</div><div id="w-wind" class="w-val">--</div></div>
                    <div class="w-item"><div class="w-label">Humidity</div><div id="w-hum" class="w-val">--%</div></div>
                    <div class="w-item"><div class="w-label">Sunrise</div><div id="w-rise" class="w-val">--:--</div></div>
                    <div class="w-item"><div class="w-label">Sunset</div><div id="w-set" class="w-val">--:--</div></div>
                </div>

                <div id="w-hourly" class="w-hourly"></div>
            </div>
        </div>

        <div class="tile area-cal">
            <div id="calendar" class="cal-grid"></div>
        </div>

        <div class="tile area-pin">
            <div class="pin-wrapper">
                <a data-pin-do="embedBoard" 
                   data-pin-board-width="900" 
                   data-pin-scale-height="1200" 
                   data-pin-scale-width="300" 
                   href="https://www.pinterest.com/pinterest/official-news/">
                </a>
            </div>
        </div>

        <div class="tile area-slide">
            <img id="slide-img" src="" alt="">
            <div id="no-img" class="no-img" style="display:none;">Add images to<br>'uploads' folder</div>
        </div>

    </div>

    <script async defer src="//assets.pinterest.com/js/pinit.js"></script>
    <script>
        // --- 1. QUOTES ---
        const quotes = [
            "Truth is the highest virtue, but higher still is truthful living.",
            "He who has no faith in himself can never have faith in God.",
            "By conquering your mind, you conquer the world.",
            "Recognize the whole human race as one.",
            "Kindness is the mother of Dharma."
        ];
        function updateQuote() {
            const h = new Date().getHours();
            document.getElementById('quote-text').innerText = '"' + quotes[h % quotes.length] + '"';
        }
        updateQuote(); setInterval(updateQuote, 3600000);

        // --- 2. TIME ---
        function updateTime() {
            const now = new Date();
            document.getElementById('clock').innerText = now.toLocaleTimeString([], {hour:'2-digit', minute:'2-digit'});
            document.getElementById('date').innerText = now.toLocaleDateString([], {weekday:'long', month:'short', day:'numeric'});
        }
        setInterval(updateTime, 1000); updateTime();

        // --- 3. WEATHER ---
        async function getWeather() {
            try {
                const res = await fetch("https://api.open-meteo.com/v1/forecast?latitude=33.15&longitude=-96.82&current_weather=true&hourly=temperature_2m,weathercode&daily=sunrise,sunset,temperature_2m_max,temperature_2m_min&temperature_unit=fahrenheit&timezone=auto&forecast_days=1");
                const data = await res.json();
                const cur = data.current_weather;
                const daily = data.daily;
                
                function getWMO(c) {
                    if(c===0) return ["☀️", "Sunny"];
                    if(c<3) return ["⛅", "Partly Cloudy"];
                    if(c<45) return ["🌫️", "Foggy"];
                    if(c<60) return ["🌧️", "Drizzle"];
                    if(c<80) return ["🌧️", "Rainy"];
                    if(c<95) return ["⛈️", "Stormy"];
                    return ["🌨️", "Snow"];
                }
                const [icon, desc] = getWMO(cur.weathercode);

                document.getElementById('w-icon').innerText = icon;
                document.getElementById('w-temp').innerText = Math.round(cur.temperature) + "°";
                document.getElementById('w-desc').innerText = desc;
                document.getElementById('w-wind').innerText = cur.windspeed + " mph";
                
                const fmtTime = (iso) => {
                    const d = new Date(iso);
                    return d.toLocaleTimeString([], {hour:'numeric', minute:'2-digit'});
                };
                document.getElementById('w-rise').innerText = fmtTime(daily.sunrise[0]);
                document.getElementById('w-set').innerText = fmtTime(daily.sunset[0]);
                document.querySelector('.w-grid .w-item:nth-child(2) .w-label').innerText = "High / Low";
                document.getElementById('w-hum').innerText = `${Math.round(daily.temperature_2m_max[0])}° / ${Math.round(daily.temperature_2m_min[0])}°`;

                let hHTML = "";
                const curHour = new Date().getHours();
                for(let i=1; i<=4; i++) {
                    const idx = curHour + i;
                    if(idx >= 24) break;
                    const temp = Math.round(data.hourly.temperature_2m[idx]);
                    const code = data.hourly.weathercode[idx];
                    const time = (curHour + i) + ":00";
                    const [subIcon, _] = getWMO(code);
                    hHTML += `<div class="h-row"><span>${time}</span><span>${subIcon} ${temp}°</span></div>`;
                }
                document.getElementById('w-hourly').innerHTML = hHTML;

            } catch(e) { console.log(e); }
        }
        getWeather(); setInterval(getWeather, 900000);

        // --- 4. CALENDAR ---
        function buildCal() {
            const con = document.getElementById('calendar');
            con.innerHTML = '';
            const t = new Date();
            const days = ['Sun','Mon','Tue','Wed','Thu','Fri','Sat'];
            for(let i=0; i<7; i++) { 
                const d = new Date(t);
                d.setDate(t.getDate() + i);
                const div = document.createElement('div');
                div.className = 'day' + (i===0?' today':'');
                div.innerHTML = `<div class="day-name">${days[d.getDay()]}</div><div class="day-num">${d.getDate()}</div>`;
                con.appendChild(div);
            }
        }
        buildCal(); setInterval(buildCal, 3600000);

        // --- 5. SLIDESHOW ---
        let images = [];
        let imgIdx = 0;
        async function loadSlideshow() {
            try {
                const res = await fetch('/api/images');
                images = await res.json();
                if(images.length === 0) {
                    document.getElementById('no-img').style.display = 'flex';
                    document.getElementById('slide-img').style.display = 'none';
                    return;
                }
                document.getElementById('no-img').style.display = 'none';
                const imgEl = document.getElementById('slide-img');
                imgEl.style.display = 'block';
                const cycle = () => {
                    imgEl.classList.remove('slide-active');
                    setTimeout(() => {
                        imgIdx = (imgIdx + 1) % images.length;
                        imgEl.src = "/uploads/" + images[imgIdx];
                        imgEl.onload = () => imgEl.classList.add('slide-active');
                    }, 1500);
                };
                imgEl.src = "/uploads/" + images[0];
                imgEl.classList.add('slide-active');
                setInterval(cycle, 15000);
            } catch(e) { console.log("Slideshow Error", e); }
        }
        loadSlideshow();
    </script>
</body>
</html>
"""

# --- 2. BLACK SCREEN ---
BLACK_HTML = """<!DOCTYPE html><html><body style="background:black;cursor:none;overflow:hidden;"></body></html>"""

# --- 3. PHONE CONTROLLER ---
PHONE_HTML = """
<!DOCTYPE html>
<html>
<head>
    <meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=1">
    <style>
        body { background: #000; color: white; font-family: sans-serif; text-align: center; padding: 30px; }
        button { display: block; width: 100%; padding: 25px; margin-bottom: 20px; font-size: 20px; border: none; border-radius: 20px; color: white; font-weight: 700; transition: transform 0.1s; }
        button:active { transform: scale(0.95); }
        .main { background: #ff4757; color: #fff; }
        .media { background: #5352ed; }
        .sys { background: #2f3542; }
        .yt { background: #FF0000; }
    </style>
</head>
<body>
    <h1>LuluMirror Hub</h1>
    <button class="main" onclick="f('dash')">Open Dashboard</button>
    <button class="yt" onclick="f('tube')">YouTube TV</button>
    <button class="media" onclick="f('spot')">Spotify</button>
    <button class="media" onclick="f('flix')">Netflix</button>
    <div style="height:40px"></div>
    <button class="sys" onclick="f('sleep')">Sleep Display</button>
    <button class="sys" onclick="f('wake')">Wake Display</button>
    <script>function f(c){fetch('/do/'+c);}</script>
</body>
</html>
"""

# --- 4. LOGIC ---
def launch(url):
    setup = "export WAYLAND_DISPLAY=wayland-0; wlr-randr --output HDMI-A-1 --transform 270;"
    cmd = f"pkill chromium; {setup} chromium --kiosk --noerrdialogs --app={url} &"
    subprocess.Popen(cmd, shell=True)

@app.route('/')
def home(): return PHONE_HTML

@app.route('/view')
def view(): return DASHBOARD_HTML

@app.route('/black')
def black(): return BLACK_HTML

@app.route('/api/images')
def get_images():
    try:
        files = [f for f in os.listdir(UPLOAD_FOLDER) if f.lower().endswith(('.png', '.jpg', '.jpeg'))]
        random.shuffle(files)
        return jsonify(files)
    except Exception as e:
        return jsonify([])

@app.route('/uploads/<path:filename>')
def serve_image(filename):
    return send_from_directory(UPLOAD_FOLDER, filename)

@app.route('/do/<cmd>')
def actions(cmd):
    if cmd == 'dash' or cmd == 'wake': launch("http://127.0.0.1:5000/view")
    elif cmd == 'sleep': launch("http://127.0.0.1:5000/black")
    elif cmd == 'tube': launch("https://www.youtube.com")
    elif cmd == 'flix': launch("https://www.netflix.com")
    elif cmd == 'spot': launch("https://open.spotify.com")
    return "ok"

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)