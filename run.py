import socket
import threading
import webbrowser

from app import config, create_app

if __name__ == "__main__":
    url = f"http://{config.HOST}:{config.PORT}"
    with socket.socket() as s:
        running = s.connect_ex((config.HOST, config.PORT)) == 0
    if running:  # already started: just open the browser
        webbrowser.open(url)
    else:
        app = create_app()
        print(f"Open {url}\nClose this window to stop the app.")
        threading.Timer(1, webbrowser.open, args=[url]).start()
        app.run(host=config.HOST, port=config.PORT, debug=False)
