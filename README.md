# Deploy to Azure

The app can run as a single-origin site on Azure App Service: FastAPI serves the built Vue files as well as the API. This keeps browser requests and the secure authentication cookies on the same HTTPS origin. SQLite and uploaded images are stored under App Service's persistent `/home` directory.

## Create the App Service

Create a **Linux Web App** using the Python 3.13 runtime. Keep it to one instance while using SQLite. In **Configuration > General settings**, set the startup command to:

```sh
bash startup.sh
```

In **Configuration > Application settings**, add:

```text
DATABASE_URL=sqlite:////home/data/saitynai.sqlite
IMAGE_STORAGE_DIR=/home/images
JWT_SECRET_KEY=<generate a long random secret>
JWT_REFRESH_COOKIE_SECURE=true
```

Turn on **HTTPS Only** in App Service **Configuration > General settings**. App Service provides HTTPS for the default `https://<app-name>.azurewebsites.net` hostname; the app keeps its secure cookies enabled on that origin. Configure a custom domain and managed certificate separately if you need your own hostname.

## Enable automatic deployment

In the GitHub repository, add these Actions secrets:

- `AZURE_WEBAPP_NAME`: the App Service name.
- `AZURE_WEBAPP_PUBLISH_PROFILE`: the XML publish profile downloaded from the App Service's Overview page.

Push to `main` or run **Deploy to Azure App Service** from the Actions tab. The workflow builds Vue, packages the Python dependencies, and deploys the complete app. Set the runtime stack to Python 3.13 and the startup command above once before the first deployment.

The app creates database tables from its SQLAlchemy models when it starts. The SQL files under `migrations/` are not automatically applied. Back up `/home/data/saitynai.sqlite` and `/home/images` independently; persistent storage is not itself a backup. Do not scale this SQLite deployment to multiple instances.
