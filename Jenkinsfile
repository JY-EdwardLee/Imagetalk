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
                    sh 'echo $DOCKER_PASS | docker login -u $DOCKER_USER --password-stdin'
                    sshagent(['dev-server-key']) {
                        sh """
                            ssh -o StrictHostKeyChecking=no ${DEPLOY_HOST} \
                            "echo ${DOCKER_PASS} | docker login -u ${DOCKER_USER} --password-stdin"
                        """
                    }
                }
            }
        }

        stage('chat-producer') {
            when { changeset "BackEnd/chat/chat-producer/**" }
            steps {
                script {
                    buildAndDeploy('chat-producer', 'BackEnd/chat/chat-producer', env.CHAT_PRODUCER_HASH, 'chat-producer-dev', 'chat-producer.env', 8081, 8080, 1)
                }
            }
        }

        stage('chat-consumer') {
            when { changeset "BackEnd/chat/chat-consumer/**" }
            steps {
                script {
                    buildAndDeploy('chat-consumer', 'BackEnd/chat/chat-consumer', env.CHAT_CONSUMER_HASH, 'chat-consumer-dev', 'chat-consumer.env', 8082, 8080, 2)
                }
            }
        }

        stage('media-producer') {
            when { changeset "BackEnd/media/media-producer/**" }
            steps {
                script {
                    buildAndDeploy('media-producer', 'BackEnd/media/media-producer', env.MEDIA_PRODUCER_HASH, 'media-producer-dev', 'media-producer.env', 8083, 8080, 2)
                }
            }
        }

        stage('media-consumer') {
            when { changeset "BackEnd/media/media-consumer/**" }
            steps {
                script {
                    buildAndDeploy('media-consumer', 'BackEnd/media/media-consumer', env.MEDIA_CONSUMER_HASH, 'media-consumer-dev', 'media-consumer.env', 8084, 8080, 2)
                }
            }
        }

        stage('auth-service') {
            when { changeset "BackEnd/auth_service/**" }
            steps {
                script {
                    buildAndDeploy('auth-service', 'BackEnd/auth_service', env.AUTH_SERVICE_HASH, 'auth-service-dev', 'auth-service.env', 8080, 8080, 2)
                }
            }
        }

        stage('frontend') {
            when { changeset "FrontEnd/**" }
            steps {
                script {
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
                }
            }
        }
    }
}

def buildAndDeploy(name, path, hash, envCred, envFile, hostPort, containerPort, replicas) {
    sh """
        docker build -t ${REGISTRY}/${name}:${hash} -t ${REGISTRY}/${name}:latest ${path}
        docker push ${REGISTRY}/${name}:${hash}
        docker push ${REGISTRY}/${name}:latest
    """

    withCredentials([file(credentialsId: envCred, variable: 'LOCAL_ENV_FILE')]) {
        sshagent(['dev-server-key']) {
            sh """
                ssh -o StrictHostKeyChecking=no ${DEPLOY_HOST} "mkdir -p ${ENV_PATH}"
                ssh -o StrictHostKeyChecking=no ${DEPLOY_HOST} "rm -f ${ENV_PATH}/${envFile}"
                scp -o StrictHostKeyChecking=no $LOCAL_ENV_FILE ${DEPLOY_HOST}:${ENV_PATH}/${envFile}
                ssh -o StrictHostKeyChecking=no ${DEPLOY_HOST} '
                    ENV_ARGS=""
                    while IFS="=" read -r key value || [ -n "\$key" ]; do
                        [[ "\$key" =~ ^[[:space:]]*# ]] && continue
                        [[ -z "\$key" ]] && continue
                        key=\$(echo "\$key" | xargs)
                        value=\$(echo "\$value" | xargs)
                        ENV_ARGS="\$ENV_ARGS --env-add \${key}=\${value}"
                    done < "${ENV_PATH}/${envFile}"

                    docker service update \
                        --image ${REGISTRY}/${name}:${hash} \
                        \$ENV_ARGS \
                        --update-order start-first \
                        --update-parallelism 1 \
                        --update-delay 5s \
                        ${name} || \
                    docker service create \
                        --name ${name} \
                        --replicas ${replicas} \
                        --network image-net \
                        --env-file ${ENV_PATH}/${envFile} \
                        --update-order start-first \
                        -p ${hostPort}:${containerPort} \
                        ${REGISTRY}/${name}:${hash}
                '
            """
        }
    }
}
