pipeline {
    agent any

    environment {
        REGISTRY = "hyobin96"
    }

    stages {
        stage('Checkout') {
            steps {
                checkout scm
                script {
                    env.CHAT_PRODUCER_HASH = sh(script: "git log -1 --pretty=format:%h -- BackEnd/chat/producer", returnStdout: true).trim()
                    env.CHAT_CONSUMER_HASH = sh(script: "git log -1 --pretty=format:%h -- BackEnd/chat/consumer", returnStdout: true).trim()
                    env.MEDIA_PRODUCER_HASH = sh(script: "git log -1 --pretty=format:%h -- BackEnd/media-producer", returnStdout: true).trim()
                    env.MEDIA_CONSUMER_HASH = sh(script: "git log -1 --pretty=format:%h -- BackEnd/media-consumer", returnStdout: true).trim()
                    env.AUTH_SERVICE_HASH   = sh(script: "git log -1 --pretty=format:%h -- BackEnd/auth-service", returnStdout: true).trim()
                    env.TEST_HASH   = sh(script: "git log -1 --pretty=format:%h -- BackEnd/test", returnStdout: true).trim()
                }
            }
        }

        stage('Docker Login') {
            steps {
                withCredentials([usernamePassword(
                    credentialsId: 'dockerhub-token',
                    usernameVariable: 'DOCKER_USER',
                    passwordVariable: 'DOCKER_PASS'
                )]) {
                    sh 'echo $DOCKER_PASS | docker login -u $DOCKER_USER --password-stdin'
                }
            }
        }

        stage('Docker Build & Push') {
            steps {
                script {
                    def services = [
                        [name: 'chat-producer', path: 'BackEnd/chat/producer', hash: env.CHAT_PRODUCER_HASH],
                        [name: 'chat-consumer', path: 'BackEnd/chat/consumer', hash: env.CHAT_CONSUMER_HASH],
                        [name: 'media-producer', path: 'BackEnd/media-producer', hash: env.MEDIA_PRODUCER_HASH],
                        [name: 'media-consumer', path: 'BackEnd/media-consumer', hash: env.MEDIA_CONSUMER_HASH],
                        [name: 'auth-service', path: 'BackEnd/auth-service', hash: env.AUTH_SERVICE_HASH],
                        [name: 'test', path: 'BackEnd/test', hash: env.TEST_HASH]
                    ]

                    // 이전 커밋이 존재하는지 체크 (초기 빌드 대비)
                    def hasPrevCommit = sh(
                        script: "git rev-parse HEAD~1 > /dev/null 2>&1",
                        returnStatus: true
                    ) == 0
                    def diffTarget = hasPrevCommit ? "HEAD~1 HEAD" : "HEAD"

                    def parallelStages = [:]

                    services.each { svc ->
                        parallelStages[svc.name] = {
                            // 경로 anchoring으로 중복 매칭 방지
                            def changed = sh(
                                script: "git diff --name-only ${diffTarget} | grep -E '^${svc.path}/' > /dev/null",
                                returnStatus: true
                            ) == 0

                            if (changed) {
                                echo "Detected changes in ${svc.name}, building..."
                                sh """
                                    docker build -t ${REGISTRY}/${svc.name}:${svc.hash} -t ${REGISTRY}/${svc.name}:latest ${svc.path}
                                    docker push ${REGISTRY}/${svc.name}:${svc.hash}
                                    docker push ${REGISTRY}/${svc.name}:latest
                                """
                            } else {
                                echo "No changes detected in ${svc.name}, skipping build."
                            }
                        }
                    }

                    parallel parallelStages
                }
            }
        }
    }
}
