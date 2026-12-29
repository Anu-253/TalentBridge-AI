# TalentBridge • cloud launch
This package includes the Fit build. Use compose.cloud.yaml explicitly on the VM. The original compose.yaml remains for Windows. No credentials are bundled.

## 1. Server
On Oracle Cloud choose an Always Free eligible Ubuntu 24.04 ARM VM.Standard.A1.Flex in your home region, up to 2 OCPUs and 12 GB total within your unused free quota. Check the cost estimate before creation. Select a public IPv4 and save the private SSH key. Limit incoming TCP 22 to your own public IP /32. Keep 80 and 443 closed initially. Never open 8127, 8000 or 11434 publicly. In Atlas Network Access allow the server outbound IP /32. Back up the database first. Reusing the working settings connects to the same database and test actions can change live records.

## 2. Windows PowerShell
Save TalentBridge-Cloud.zip to Downloads. Replace the IP and key path below with your own. Verify the server identity when connecting. Keep secrets out of chat and Git. Locate the working backend/.env from the extracted Fit folder, preserving the signing key, Gmail settings and exact Atlas database name (possibly y).

    $server = "ubuntu@YOUR_VM_IP"
    $key = "$HOME\Downloads\YOUR_KEY.key"
    $settings = Read-Host "Full path to your working backend .env file without quotes"
    if (!(Test-Path -LiteralPath $settings -PathType Leaf)) { throw "Settings file missing" }
    ssh -i $key $server "mkdir -p -m 700 ~/tb"
    scp -i $key "$HOME\Downloads\TalentBridge-Cloud.zip" "${server}:tb/"
    scp -i $key $settings "${server}:tb/settings.private"
    ssh -i $key $server

## 3. On the Ubuntu server
Use a fresh VM. Stop on any error.

    sudo apt update
    sudo apt install -y docker.io docker-compose-v2 unzip curl
    sudo systemctl enable --now docker
    cd ~/tb
    unzip TalentBridge-Cloud.zip
    cd TalentBridge-Cloud
    mv ../settings.private backend/.env
    chmod 600 backend/.env
    sudo docker compose -f compose.cloud.yaml up -d --build --wait
    sudo docker compose -f compose.cloud.yaml exec ollama ollama pull qwen2.5:3b
    curl -f http://127.0.0.1:8127/health
    curl -fI http://127.0.0.1:8127/portal/

If startup fails check sudo docker compose -f compose.cloud.yaml logs --tail 50 portal privately. Check Atlas IP access and settings. CPU inference can be slow.

## 4. Private test
Open a second PowerShell and set $key and $server again as above. Leave this command running.

    ssh -i $key -N -L 18127:127.0.0.1:8127 $server

Open http://localhost:18127/portal/ in a private window. Test both signups with real email codes, existing login and MFA, a test job and application, experience after refresh, fit details, Pip text and voice, upload and download, notifications, and sign-out. Use test accounts and dummy resumes. Check that each role sees only its own private data.

## 5. Existing resume files
Atlas alone may not include uploaded files. If needed, pause uploads during migration. In Windows PowerShell check docker volume ls and confirm talentbridge-atlas_resumes is the working volume. With $server and $key set, run from a private, non-synced directory. Skip if there are no files to migrate.

    docker run --rm -v talentbridge-atlas_resumes:/src:ro -v "${PWD}:/out" alpine tar -C /src -czf /out/resumes.tgz .
    scp -i $key resumes.tgz "${server}:tb/"

On Ubuntu from ~/tb/TalentBridge-Cloud, restore only into an empty uploads volume before new uploads. If files already exist, reconcile separately.

    sudo docker compose -f compose.cloud.yaml exec -T portal python -c "import os; print(len(os.listdir('/srv/uploads')))"
    sudo docker compose -f compose.cloud.yaml exec -T portal tar -xzf - -C /srv/uploads < ../resumes.tgz

Verify downloads and remove temporary archives privately. Back up the volume separately. Never use down -v to restart.

## 6. Publish after private tests
Point a hostname you control to the VM public IPv4 with a DNS A record. Allow inbound TCP 80 and 443 at the cloud and server firewalls. Replace the hostname below, without https or slashes. Run from ~/tb/TalentBridge-Cloud on Ubuntu.

    echo 'SITE_HOST=your.actual.hostname' > .env
    sudo docker compose -f compose.cloud.yaml --profile public up -d --wait
    curl -fI https://your.actual.hostname/portal/

Visit the HTTPS address from a phone on mobile data. Repeat the tests above. To take the public site offline, run sudo docker compose -f compose.cloud.yaml --profile public stop gateway and close 80/443. Keep the local project and backups until verified.
