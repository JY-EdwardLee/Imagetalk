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
                    // 서비스별 정보 (경로, 이름, 해시 변수명)
                    services = [
                        [name: 'chat-producer',    path: 'BackEnd/chat/producer',    var: 'CHAT_PRODUCER_HASH'],
                        [name: 'chat-consumer',    path: 'BackEnd/chat/consumer',    var: 'CHAT_CONSUMER_HASH'],
                        [name: 'media-producer',   path: 'BackEnd/media-producer',   var: 'MEDIA_PRODUCER_HASH'],
                        [name: 'media-consumer',   path: 'BackEnd/media-consumer',   var: 'MEDIA_CONSUMER_HASH'],
                        [name: 'auth-service',     path: 'BackEnd/auth-service',     var: 'AUTH_SERVICE_HASH'],
                        [name: 'test',             path: 'BackEnd/test',             var: 'TEST_HASH']
                    ]

                    // 각 서비스별 git hash 환경변수 생성
                    services.each { svc ->
                        def hash = sh(
                            script: "git log -1 --pretty=format:%h -- ${svc.path}",
                            returnStdout: true
                        ).trim()
                        env."${svc.var}" = hash
                    }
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
                    def parallelStages = [:]

                    services.each { svc ->
                        def imageName = "${REGISTRY}/${svc.name}"
                        def imageTag = env."${svc.var}"
                        def buildPath = svc.path

                        parallelStages[svc.name] = {
                            when { changeset "${buildPath}/**" }
                            sh """
                                docker build -t ${imageName}:${imageTag} -t ${imageName}:latest ${buildPath}
                                docker push ${imageName}:${imageTag}
                                docker push ${imageName}:latest
                            """
                        }
                    }

                    parallel parallelStages
                }
            }
        }
    }
}
