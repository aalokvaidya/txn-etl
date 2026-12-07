pipeline {
    agent any

    parameters {
        string(name: 'DB_DSN', defaultValue: 'safehouse:1521/midb',
               description: 'host:port/service_name')
    }

    triggers { pollSCM('H/2 * * * *') }   // check GitHub about every 2 minutes

    environment {
        PYTHON = 'python3.11'
        TARGET = 'jamesbond@skyfall'
        DB_DSN = "${params.DB_DSN}"
    }

    stages {
        stage('Setup') {
            steps {
                sh '''
                    $PYTHON -m venv .venv
                    .venv/bin/pip install -q -r requirements.txt -r requirements-dev.txt
                '''
            }
        }
        stage('Lint') {
            steps { sh '.venv/bin/ruff check app tests' }
        }
        stage('Test') {
            steps { sh '.venv/bin/pytest -q' }
        }
        stage('Deploy to skyfall') {
            steps {
                withCredentials([sshUserPrivateKey(credentialsId: 'skyfall-ssh',
                                                   keyFileVariable: 'KEY')]) {
                    sh '''
                        tar czf txn-etl.tar.gz app data requirements.txt
                        scp -i "$KEY" txn-etl.tar.gz "$TARGET:/tmp/"
                        ssh -i "$KEY" "$TARGET" "mkdir -p ~/txn-etl &&
                            tar xzf /tmp/txn-etl.tar.gz -C ~/txn-etl &&
                            cd ~/txn-etl &&
                            $PYTHON -m venv .venv &&
                            .venv/bin/pip install -q -r requirements.txt"
                    '''
                }
            }
        }
        stage('Run ETL') {
            steps {
                withCredentials([
                    sshUserPrivateKey(credentialsId: 'skyfall-ssh', keyFileVariable: 'KEY'),
                    usernamePassword(credentialsId: 'oracle-etl',
                                     usernameVariable: 'DB_USER',
                                     passwordVariable: 'DB_PASSWORD')
                ]) {
                    // password goes over stdin so it never appears in a process list
                    sh '''
                        printf '%s\\n' "$DB_PASSWORD" | ssh -i "$KEY" "$TARGET" "
                            read -r DB_PASSWORD && export DB_PASSWORD &&
                            cd ~/txn-etl &&
                            DB_USER='$DB_USER' DB_DSN='$DB_DSN' .venv/bin/python app/etl.py data/transactions.csv"
                    '''
                }
            }
        }
    }

    post {
        success { echo 'Mission accomplished' }
        failure { echo 'Pipeline failed, check the stage logs' }
    }
}
