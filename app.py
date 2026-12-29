"""Start the RepoGuide web server: python app.py"""

import config
from repoguide.web import create_app

app = create_app()

if __name__ == "__main__":
    # 127.0.0.1 means only this computer can reach the server.
    app.run(host="127.0.0.1", port=config.PORT, debug=config.DEBUG)
