# txn-etl

git push -> Jenkins (safehouse) -> lint, test -> deploy to skyfall -> load Oracle (safehouse)

## 1. Both VMs
    sudo dnf install -y python3.11 python3.11-pip git
If the package is not found, check your Oracle Linux version: cat /etc/oracle-release

## 2. SSH from Jenkins to skyfall (on safehouse)
    sudo -u jenkins -H bash
    mkdir -p ~/.ssh && chmod 700 ~/.ssh
    ssh-keygen -t ed25519 -f ~/.ssh/skyfall -N ""
    ssh-copy-id -i ~/.ssh/skyfall.pub jamesbond@skyfall
    ssh -i ~/.ssh/skyfall jamesbond@skyfall hostname   # accept the host key
    cat ~/.ssh/skyfall                                 # paste into Jenkins
    exit

## 3. Oracle (on safehouse)
    lsnrctl status                                  # note the PDB service name
    sudo firewall-cmd --permanent --add-port=1521/tcp
    sudo firewall-cmd --reload
Run sql/create_user.sql as SYSTEM, then sql/schema.sql as etl_app.
skyfall must resolve the name "safehouse" (add it to /etc/hosts if needed).

## 4. Jenkins credentials (Manage Jenkins -> Credentials)
| ID          | Kind                          | Value                        |
|-------------|-------------------------------|------------------------------|
| skyfall-ssh | SSH Username with private key | jamesbond + key from step 2  |
| oracle-etl  | Username with password        | etl_app + your password      |

## 5. Push to GitHub (create an empty repo first)
    git init -b main
    git add .
    git commit -m "Initial pipeline"
    git remote add origin https://github.com/<you>/txn-etl.git
    git push -u origin main
GitHub asks for a personal access token instead of your password.

## 6. Jenkins job
New Item -> Pipeline -> Definition: Pipeline script from SCM -> Git -> repo URL,
branch */main, script path Jenkinsfile. For a private repo, add a token credential.
Click "Build Now" once; this also registers polling and the DB_DSN parameter.
If your service name is not FREEPDB1, use "Build with Parameters" and change the
default in the Jenkinsfile.

## Expected result
The log shows good=3 rejected=5. Reruns skip transactions already loaded,
but add the 5 rejects to txn_rejects again.
