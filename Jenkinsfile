pipeline {
    agent any

    triggers {
        githubPush()                       // started by the GitHub webhook
    }

    options {
        skipDefaultCheckout()
        disableConcurrentBuilds()
        timestamps()
        timeout(time: 40, unit: 'MINUTES')
        buildDiscarder(logRotator(numToKeepStr: '10'))
    }

    environment {
        NOTIFY_EMAIL = 'talalhamid100@gmail.com'      // CHANGE THIS
        PYTHON_IMAGE = 'python:3.12-slim-bookworm'
        WEB_IMAGE    = "tasktrack-web:${BUILD_NUMBER}"
        TEST_IMAGE   = "tasktrack-tests:${BUILD_NUMBER}"
        DB_PASSWORD  = credentials('tasktrack-db-password')
    }

    stages {
        stage('Stage 1: Code Linting') {
            steps {
                sh 'rm -rf reports dist .venv .home'
                checkout scm
                sh 'mkdir -p reports dist .home'
                script {
                    docker.image(env.PYTHON_IMAGE).inside {
                        withEnv(["HOME=${env.WORKSPACE}/.home"]) {
                            sh '''
                                python -m venv .venv
                                .venv/bin/pip install --quiet flake8
                                .venv/bin/flake8 --tee --output-file=reports/flake8.txt app selenium-tests
                                echo "Linting passed: no issues found." | tee -a reports/flake8.txt
                            '''
                        }
                    }
                }
            }
            post {
                always {
                    archiveArtifacts artifacts: 'reports/flake8.txt', allowEmptyArchive: true
                }
            }
        }

        stage('Stage 2: Code Build') {
            steps {
                script {
                    docker.image(env.PYTHON_IMAGE).inside {
                        withEnv(["HOME=${env.WORKSPACE}/.home"]) {
                            sh '''
                                .venv/bin/pip install --quiet -r app/requirements.txt
                                .venv/bin/pip check
                                .venv/bin/python -m compileall -q app
                                cd app && ../.venv/bin/python -c "import app; print('Application imported successfully')"
                            '''
                        }
                    }
                }
                sh 'tar --exclude=__pycache__ -czf "dist/tasktrack-${BUILD_NUMBER}.tar.gz" app'
                archiveArtifacts artifacts: 'dist/*.tar.gz'
            }
        }

        stage('Stage 3: Containerized Deployment') {
            steps {
                script {
                    docker.build(env.WEB_IMAGE, './app')
                }
                sh '''
                    docker compose up -d --wait --wait-timeout 240
                    docker compose ps
                    echo "Checking the application on port 5000:"
                    curl --fail --silent --show-error --retry 10 --retry-delay 3 --retry-all-errors http://localhost:5000/health
                '''
            }
            post {
                failure {
                    sh 'docker compose logs --tail=60 || true'
                }
            }
        }

        stage('Stage 4: Containerized Selenium Testing') {
            steps {
                script {
                    docker.build(env.TEST_IMAGE, './selenium-tests')
                }
                sh '''
                    docker run --rm \
                        --network tasktrack-net \
                        --shm-size=1g \
                        --user "$(id -u):$(id -g)" \
                        -e BASE_URL=http://tasktrack-web:5000 \
                        -v "$WORKSPACE/reports:/reports" \
                        "$TEST_IMAGE"
                '''
            }
            post {
                always {
                    junit testResults: 'reports/report.xml', allowEmptyResults: true
                }
            }
        }
    }

    // Stage 5: Email Notification. "post / always" runs for success and failure.
    post {
        always {
            // If an earlier stage failed, Selenium never ran. Say so in report.xml,
            // so that the email still has its attachment.
            sh '''
                mkdir -p reports
                if [ ! -f reports/report.xml ]; then
                    printf '%s\\n' \
                      '<?xml version="1.0" encoding="utf-8"?>' \
                      '<testsuites><testsuite name="selenium" tests="1" failures="0" errors="0" skipped="1">' \
                      '<testcase classname="selenium" name="not_executed"><skipped message="Selenium tests did not run because an earlier stage failed"/></testcase>' \
                      '</testsuite></testsuites>' > reports/report.xml
                fi
            '''
            archiveArtifacts artifacts: 'reports/report.xml', allowEmptyArchive: true
            emailext(
                to: env.NOTIFY_EMAIL,
                subject: "Jenkins ${currentBuild.currentResult}: ${env.JOB_NAME} #${env.BUILD_NUMBER}",
                mimeType: 'text/html',
                body: """
                    <h3>CI/CD pipeline finished</h3>
                    <p><b>Job:</b> ${env.JOB_NAME}</p>
                    <p><b>Build number:</b> ${env.BUILD_NUMBER}</p>
                    <p><b>Status:</b> ${currentBuild.currentResult}</p>
                    <p><b>Build URL:</b> <a href="${env.BUILD_URL}">${env.BUILD_URL}</a></p>
                    <p>The Selenium report (report.xml) is attached.</p>
                """,
                attachmentsPattern: 'reports/report.xml'
            )
        }
        cleanup {
            // Free disk space. The running application is not touched.
            sh '''
                docker image rm "$TEST_IMAGE" || true
                docker image prune -f || true
            '''
        }
    }
}
