pipeline {
    agent any

	// 병렬 처리 중 하나가 실패해도 나머지는 실행
	options {
        parallelsAlwaysFailFast(false)
    }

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
            parallel {
                stage('chat-producer') {
                    when { changeset "BackEnd/chat/producer/**" }
                    steps {
                        sh """
                            docker build -t ${REGISTRY}/chat-producer:${CHAT_PRODUCER_HASH} -t ${REGISTRY}/chat-producer:latest chat/producer
                            docker push ${REGISTRY}/chat-producer:${CHAT_PRODUCER_HASH}
                            docker push ${REGISTRY}/chat-producer:latest
                        """
                    }
                }

                stage('chat-consumer') {
                    when { changeset "BackEnd/chat/consumer/**" }
                    steps {
                        sh """
                            docker build -t ${REGISTRY}/chat-consumer:${CHAT_CONSUMER_HASH} -t ${REGISTRY}/chat-consumer:latest chat/consumer
                            docker push ${REGISTRY}/chat-consumer:${CHAT_CONSUMER_HASH}
                            docker push ${REGISTRY}/chat-consumer:latest
                        """
                    }
                }

                stage('media-producer') {
                    when { changeset "BackEnd/media-producer/**" }
                    steps {
                        sh """
                            docker build -t ${REGISTRY}/media-producer:${MEDIA_PRODUCER_HASH} -t ${REGISTRY}/media-producer:latest media-producer
                            docker push ${REGISTRY}/media-producer:${MEDIA_PRODUCER_HASH}
                            docker push ${REGISTRY}/media-producer:latest
                        """
                    }
                }

                stage('media-consumer') {
                    when { changeset "BackEnd/media-consumer/**" }
                    steps {
                        sh """
                            docker build -t ${REGISTRY}/media-consumer:${MEDIA_CONSUMER_HASH} -t ${REGISTRY}/media-consumer:latest media-consumer
                            docker push ${REGISTRY}/media-consumer:${MEDIA_CONSUMER_HASH}
                            docker push ${REGISTRY}/media-consumer:latest
                        """
                    }
                }

                stage('auth-service') {
                    when { changeset "BackEnd/auth-service/**" }
                    steps {
                        sh """
                            docker build -t ${REGISTRY}/auth-service:${AUTH_SERVICE_HASH} -t ${REGISTRY}/auth-service:latest auth-service
                            docker push ${REGISTRY}/auth-service:${AUTH_SERVICE_HASH}
                            docker push ${REGISTRY}/auth-service:latest
                        """
                    }
                }

				stage('test'){
					when { changeset "BackEnd/test/**" }
					steps {
						sh """
							docker build -t ${REGISTRY}/test:${TEST_HASH} -t ${REGISTRY}/test:latest test
                            docker push ${REGISTRY}/test:${TEST_HASH}
                            docker push ${REGISTRY}/test:latest
						"""
					}
				}
            }
        }
    }
}
