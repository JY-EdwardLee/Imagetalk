pipeline {
    agent any

    environment {
        REGISTRY = "hyobin96"
        DEPLOY_HOST = "ubuntu@3.27.249.26"
        ENV_PATH = "/opt/env"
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
                    env.TEST_HASH           = sh(script: "git log -1 --pretty=format:%h -- BackEnd/test", returnStdout: true).trim()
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
					// 1. Jenkins 서버 로그인
					sh 'echo $DOCKER_PASS | docker login -u $DOCKER_USER --password-stdin'

					// 2. 배포 서버 로그인
					sshagent(['deploy-server-key']) {
						sh """
							ssh -o StrictHostKeyChecking=no ${DEPLOY_HOST} \
							"echo ${DOCKER_PASS} | docker login -u ${DOCKER_USER} --password-stdin"
						"""
					}
				}
			}
		}

        stage('Docker Build & Deploy') {
            steps {
                script {
                    def services = [
                        [name: 'chat-producer', path: 'BackEnd/chat/producer', hash: env.CHAT_PRODUCER_HASH, envCred: 'chat-producer', envFile: 'chat-producer.env', hostPort: 8081, containerPort: 8080],
                        [name: 'chat-consumer', path: 'BackEnd/chat/consumer', hash: env.CHAT_CONSUMER_HASH, envCred: 'chat-consumer', envFile: 'chat-consumer.env', hostPort: 8082, containerPort: 8080],
                        [name: 'media-producer', path: 'BackEnd/media-producer', hash: env.MEDIA_PRODUCER_HASH, envCred: 'media-producer', envFile: 'media-producer.env', hostPort: 8083, containerPort: 8080],
                        [name: 'media-consumer', path: 'BackEnd/media-consumer', hash: env.MEDIA_CONSUMER_HASH, envCred: 'media-consumer', envFile: 'media-consumer.env', hostPort: 8084, containerPort: 8080],
                        [name: 'auth-service', path: 'BackEnd/auth-service', hash: env.AUTH_SERVICE_HASH, envCred: 'auth-service', envFile: 'auth.env', hostPort: 8080, containerPort: 8080],
                        [name: 'test', path: 'BackEnd/test', hash: env.TEST_HASH, envCred: 'test', envFile: 'test.env', hostPort: 8090, containerPort: 8080]
                    ]

                    // 초기 빌드 예외 처리
                    def hasPrevCommit = sh(
                        script: "git rev-parse HEAD~1 > /dev/null 2>&1",
                        returnStatus: true
                    ) == 0
                    def diffTarget = hasPrevCommit ? "HEAD~1 HEAD" : "HEAD"

                    def parallelStages = [:]

                    services.each { svc ->
                        parallelStages[svc.name] = {
                            def changed = sh(
                                script: "git diff --name-only ${diffTarget} | grep -E '^${svc.path}/' > /dev/null",
                                returnStatus: true
                            ) == 0

                            if (changed) {
                                echo "Detected changes in ${svc.name}, building and deploying..."

                                // 1. Build & Push
                                sh """
                                    docker build -t ${REGISTRY}/${svc.name}:${svc.hash} -t ${REGISTRY}/${svc.name}:latest ${svc.path}
                                    docker push ${REGISTRY}/${svc.name}:${svc.hash}
                                    docker push ${REGISTRY}/${svc.name}:latest
                                """

                                // 2. Secret file로 env 덮어쓰기
                                withCredentials([file(credentialsId: svc.envCred, variable: 'LOCAL_ENV_FILE')]) {
                                    sshagent(['deploy-server-key']) {
                                        sh """
                                        	ssh -o StrictHostKeyChecking=no ${DEPLOY_HOST} "mkdir -p ${ENV_PATH}"
                                            scp -o StrictHostKeyChecking=no $LOCAL_ENV_FILE ${DEPLOY_HOST}:${ENV_PATH}/${svc.envFile}
                                        """

                                        // 3. Swarm 배포 (update or create)
										sh """
											ssh -o StrictHostKeyChecking=no ${DEPLOY_HOST} "
												docker service update \
													--image ${REGISTRY}/${svc.name}:${svc.hash} \
													--env-file ${ENV_PATH}/${svc.envFile} \
													--update-order start-first \
													--update-parallelism 1 \
													--update-delay 5s \
													${svc.name} || \
												docker service create \
													--name ${svc.name} \
													--replicas 2 \
													--network image-net \
													--env-file ${ENV_PATH}/${svc.envFile} \
													--update-order start-first \
													-p ${svc.hostPort}:${svc.containerPort} \
													${REGISTRY}/${svc.name}:${svc.hash}
											"
										"""
                                    }
                                }
                            } else {
                                echo "No changes detected in ${svc.name}, skipping build and deploy."
                            }
                        }
                    }

                    parallel parallelStages
                }
            }
        }
    }
}
