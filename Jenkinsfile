pipeline {
    agent any

    options {
        disableConcurrentBuilds()
    }

    environment {
        TEST_REPO = 'https://github.com/Saad-Ahmed-DS/taskapp-test.git'
    }

    stages {
        stage('Checkout') {
            steps {
                checkout scm
                script {
                    env.PUSHER_EMAIL = sh(
                        script: 'git log -1 --pretty=%ae',
                        returnStdout: true
                    ).trim()
                }
            }
        }

        stage('Build and Deploy') {
            steps {
                sh 'docker compose up -d --build --wait'
            }
        }

        stage('Test') {
            steps {
                sh 'rm -rf results tests'

                dir('tests') {
                    git branch: 'main',
                        url: env.TEST_REPO,
                        changelog: false,
                        poll: false
                }

                sh 'docker build -t taskapp-tests tests'
                sh 'docker rm -f taskapp-test-run || true'

                script {
                    def status = sh(
                        returnStatus: true,
                        script: 'docker run --name taskapp-test-run --network host -e BASE_URL=http://localhost:5000 taskapp-tests'
                    )

                    sh 'mkdir -p results'
                    sh 'docker cp taskapp-test-run:/tests/results/. results/'
                    sh 'docker rm -f taskapp-test-run'

                    if (status != 0) {
                        error('Selenium tests failed')
                    }
                }
            }
        }
    }

    post {
        always {
            script {
                def r = junit(
                    testResults: 'results/report.xml',
                    allowEmptyResults: true
                )

                emailext(
                    to: env.PUSHER_EMAIL,
                    subject: "${env.JOB_NAME} #${env.BUILD_NUMBER}: ${currentBuild.currentResult}",
                    body: """Build result: ${currentBuild.currentResult}
Total tests: ${r.totalCount}
Passed: ${r.passCount}
Failed: ${r.failCount}
Skipped: ${r.skipCount}
Build URL: ${env.BUILD_URL}""",
                    attachmentsPattern: 'results/report.xml',
                    attachLog: false
                )
            }
        }
    }
}
