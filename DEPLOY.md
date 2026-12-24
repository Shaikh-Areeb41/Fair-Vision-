# Running FairVision on your own server

For a Linux laptop with Docker, published through a Cloudflare Tunnel. No router ports are opened.

**How a change reaches the server:** you push to the deploy branch, GitHub Actions tests it, and within about five minutes the server notices, backs up the database, builds and restarts. If the new version does not start, the previous one is started again and the bad commit is skipped. GitHub never connects to your laptop and holds no password for it.

Anyone who can push to the deploy branch can run code on the server, so protect your GitHub account with two-factor sign-in.

## 1. Prepare the laptop

These commands are for Ubuntu, from [Docker's install guide](https://docs.docker.com/engine/install/ubuntu/). For Debian, use `linux/debian` in place of `linux/ubuntu` in both addresses. Other systems have their own page in that guide.

First remove any unofficial Docker packages. It is fine if `apt` says none are installed:

```sh
sudo apt remove $(dpkg --get-selections docker.io docker-compose docker-compose-v2 docker-doc docker-buildx podman-docker containerd runc | cut -f1)
```

Add Docker's package repository:

```sh
sudo apt update
sudo apt install ca-certificates curl
sudo install -m 0755 -d /etc/apt/keyrings
sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
sudo chmod a+r /etc/apt/keyrings/docker.asc
sudo tee /etc/apt/sources.list.d/docker.sources <<EOF
Types: deb
URIs: https://download.docker.com/linux/ubuntu
Suites: $(. /etc/os-release && echo "${UBUNTU_CODENAME:-$VERSION_CODENAME}")
Components: stable
Architectures: $(dpkg --print-architecture)
Signed-By: /etc/apt/keyrings/docker.asc
EOF
sudo apt update
```

Install Docker with Compose, and the other tools the server needs:

```sh
sudo apt install docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin git curl python3 openssl
```

Start Docker at every boot, and check that it works:

```sh
sudo systemctl enable --now docker
sudo docker run hello-world
docker compose version
```

Let your user run Docker without `sudo`, then log out and back in. This gives that user full control of the laptop:

```sh
sudo usermod -aG docker "$USER"
```

So that closing the lid does not stop the server, set `HandleLidSwitch=ignore` in `/etc/systemd/logind.conf` and restart the laptop.

## 2. Get the code and set it up

```sh
git clone https://github.com/Shaikh-Areeb41/Fair-Vision-.git fairvision
cd fairvision
cp .env.example .env
chmod 600 .env
```

In `.env`, set `POSTGRES_PASSWORD` to a long random value (`openssl rand -hex 24`), and remove the `#` before `COMPOSE_FILE` and `DEPLOY_BRANCH`. The server follows `DEPLOY_BRANCH`, which is `main`.

Choose the user name and password for the `/docs` page. The app itself asks for none. `openssl` asks for the password twice. Replace `areeb` with the name you want:

```sh
printf 'areeb:%s\n' "$(openssl passwd -apr1)" > deploy/auth/htpasswd
```

## 3. Start it

```sh
docker compose up -d --build --wait
./deploy/install.sh
```

It now answers on the laptop at http://localhost:8080, and updates itself.

## 4. When the domain is ready

The domain's DNS must be managed by Cloudflare.

1. In the Cloudflare Zero Trust dashboard, create a tunnel (Networks, then Tunnels) and copy its token.
2. Give the tunnel a public hostname, for example `fairvision.example.com`, with the service `http://frontend:80`.
3. In `.env`, add the hostname to `FAIRVISION_ALLOWED_HOSTS` (for example `localhost,127.0.0.1,fairvision.example.com`), and set `COMPOSE_PROFILES=tunnel` and `TUNNEL_TOKEN`.
4. Run `docker compose up -d --wait`.

## 5. Turn on the language model (optional)

Without this, every check runs a fixed set of tests. With it, a Gemini model chooses the tests. The verdict comes from FairVision either way.

1. Create a key in [Google AI Studio](https://aistudio.google.com/apikey), and look up your project's daily limit on its [rate limit page](https://aistudio.google.com/rate-limit). Never commit the key or paste it into a chat.
2. In `.env`, set:

   ```sh
   FAIRVISION_MODEL=google:gemini-3.5-flash-lite
   GOOGLE_API_KEY=your-key
   FAIRVISION_DAILY_AI_CHECKS=25
   ```

3. Run `docker compose up -d --wait`.
4. In the app, open the sample, tick the box that allows sending to `google:gemini-3.5-flash-lite`, and run the check. If it says the language model was unavailable, `docker compose logs backend` says why.

One check makes up to 16 requests, not counting retries, so 25 checks stay within 400 a day. If your limit is lower, divide it by 16 and use that. The count is shared by every visitor and restarts at midnight Pacific time, when Google's does. Once it is reached, checks run the fixed tests. On a free key, Google may use what is sent to improve its products, so use sample data only.

## Looking after it

| Task | Command |
| --- | --- |
| Try the API in a browser | open `/docs` on your domain. "Try it out" changes real data |
| Watch deployments | `journalctl -u fairvision-deploy -f` |
| Deploy now | `sudo systemctl start fairvision-deploy` |
| See the services | `docker compose ps` |
| Stop deploying | `sudo systemctl disable --now fairvision-deploy.timer` |
| Retry a skipped commit | `rm .git/failed` |

## Limits

- There is no login. Anyone who knows the address can see every check and uploaded file, and delete them, through the app or `/api`. The password on `/docs` hides that page only. Do not put real records on it.
- The last seven database backups are in `backups/`. They stay on the same laptop, and uploaded CSV files are not in them.
- Going back to the previous version does not undo a change to the database.
- Cloudflare's free plan limits an upload to 100 MB.
