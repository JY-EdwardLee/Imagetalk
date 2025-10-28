pipeline {
    agent any

    environment {
        REGISTRY = "hyobin96"
        DEPLOY_HOST = "ubuntu@15.134.72.103"
        ENV_PATH = "/opt/env.dev"
        FRONT_DEPLOY_PATH = "/home/ubuntu/gateway/share/nginx/react"
    }

    stages {
        stage('Checkout') {
            steps {
                checkout scm
                script {
                    env.CHAT_PRODUCER_HASH = sh(script: "git log -1 --pretty=format:%h -- BackEnd/chat/chat-producer", returnStdout: true).trim()
                    env.CHAT_CONSUMER_HASH = sh(script: "git log -1 --pretty=format:%h -- BackEnd/chat/chat-consumer", returnStdout: true).trim()
                    env.MEDIA_PRODUCER_HASH = sh(script: "git log -1 --pretty=format:%h -- BackEnd/media/media-producer", returnStdout: true).trim()
                    env.MEDIA_CONSUMER_HASH = sh(script: "git log -1 --pretty=format:%h -- BackEnd/media/media-consumer", returnStdout: true).trim()
                    env.AUTH_SERVICE_HASH   = sh(script: "git log -1 --pretty=format:%h -- BackEnd/auth_service", returnStdout: true).trim()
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
					sshagent(['dev-server-key']) {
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
                        [name: 'chat-producer', path: 'BackEnd/chat/chat-producer', hash: env.CHAT_PRODUCER_HASH, envCred: 'chat-producer-dev', envFile: 'chat-producer.env', hostPort: 8081, containerPort: 8080, replicas: 1, network: 'image-net'],
                        [name: 'chat-consumer', path: 'BackEnd/chat/chat-consumer', hash: env.CHAT_CONSUMER_HASH, envCred: 'chat-consumer-dev', envFile: 'chat-consumer.env', hostPort: 8082, containerPort: 8080, replicas: 2, network: 'image-net'],
                        [name: 'media-producer', path: 'BackEnd/media/media-producer', hash: env.MEDIA_PRODUCER_HASH, envCred: 'media-producer-dev', envFile: 'media-producer.env', hostPort: 8083, containerPort: 8080, replicas: 2, network: 'image-net'],
                        [name: 'media-consumer', path: 'BackEnd/media/media-consumer', hash: env.MEDIA_CONSUMER_HASH, envCred: 'media-consumer-dev', envFile: 'media-consumer.env', hostPort: 8084, containerPort: 8080, replicas: 2, network: 'image-net'],
                        [name: 'auth-service', path: 'BackEnd/auth_service', hash: env.AUTH_SERVICE_HASH, envCred: 'auth-service-dev', envFile: 'auth-service.env', hostPort: 8080, containerPort: 8080, replicas: 2, network: 'image-net'],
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
                                    sshagent(['dev-server-key']) {
                                        sh """
                                        	ssh -o StrictHostKeyChecking=no ${DEPLOY_HOST} "mkdir -p ${ENV_PATH}"
                                        	ssh -o StrictHostKeyChecking=no ${DEPLOY_HOST} "rm -f ${ENV_PATH}/${svc.envFile}"
                                            scp -o StrictHostKeyChecking=no $LOCAL_ENV_FILE ${DEPLOY_HOST}:${ENV_PATH}/${svc.envFile}
                                        """

										// 3. Swarm 배포 (update or create)
										sh """
											ssh -o StrictHostKeyChecking=no ${DEPLOY_HOST} '
												# 환경 변수 파일을 파싱하여 --env-add 인자 생성
												ENV_ARGS=""
												while IFS="=" read -r key value || [ -n "\$key" ]; do
													# 주석과 빈 줄 건너뛰기
													[[ "\$key" =~ ^[[:space:]]*# ]] && continue
													[[ -z "\$key" ]] && continue

													# 앞뒤 공백 제거
													key=\$(echo "\$key" | xargs)
													value=\$(echo "\$value" | xargs)

													ENV_ARGS="\$ENV_ARGS --env-add \${key}=\${value}"
												done < "${ENV_PATH}/${svc.envFile}"

												# 디버깅: ENV_ARGS 출력
        										echo "ENV_ARGS: \$ENV_ARGS"

												# 서비스 업데이트 시도
												docker service update \
													--image ${REGISTRY}/${svc.name}:${svc.hash} \
													\$ENV_ARGS \
													--update-order start-first \
													--update-parallelism 1 \
													--update-delay 5s \
													${svc.name} || \
												# 서비스가 없으면 생성
												docker service create \
													--name ${svc.name} \
													--replicas ${svc.replicas} \
													--network ${svc.network} \
													--env-file ${ENV_PATH}/${svc.envFile} \
													--update-order start-first \
													-p ${svc.hostPort}:${svc.containerPort} \
													${REGISTRY}/${svc.name}:${svc.hash}
											'
										"""
                                    }
                                }
                            } else {
                                echo "No changes detected in ${svc.name}, skipping build and deploy."
                            }
                        }
                    }

                    // 프론트엔드
                    parallelStages['frontend'] = {
                        def feChanged = sh(
                            script: "git diff --name-only ${diffTarget} | grep -E '^FrontEnd/' > /dev/null",
                            returnStatus: true
                        ) == 0

                        if (feChanged) {
                            echo "Detected changes in FrontEnd, building..."

                            withCredentials([file(credentialsId: 'frontend-dev', variable: 'FRONT_ENV_FILE')]) {
                                sh "cp $FRONT_ENV_FILE FrontEnd/.env"
                            }

                            docker.image('node:20-alpine').inside {
                                sh """
                                    cd FrontEnd
                                    npm i
                                    npm run build
                                """
                            }
                            sshagent(['dev-server-key']) {
                                sh """
                                        ssh -o StrictHostKeyChecking=no ${DEPLOY_HOST} "rm -rf ${FRONT_DEPLOY_PATH}/*"
                                        scp -o StrictHostKeyChecking=no -r FrontEnd/dist/* ${DEPLOY_HOST}:${FRONT_DEPLOY_PATH}/
                                """
                            }
                        } else {
                            echo "No changes detected in FrontEnd, skipping build and deploy."
                        }
                    }

                    parallel parallelStages
                }
            }
        }
    }
}
