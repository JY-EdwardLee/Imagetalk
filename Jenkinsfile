pipeline {
    agent any

    environment {
        IMAGE_NAME = "hyobin96/test-app"
        IMAGE_TAG = "${new Date().format('yyyyMMdd-HHmm')}"
    }

    stages {
        stage('Checkout') {
            steps {
                checkout scm
            }
        }

        stage('Build & Push') {
            when {
                changeset "**/test/**"   // test 폴더에 변경이 있을 때만 실행
            }
            steps {
                withCredentials([usernamePassword(
                    credentialsId: 'dockerhub-token', // Jenkins에 등록된 Docker Hub 계정
                    usernameVariable: 'DOCKER_USER',
                    passwordVariable: 'DOCKER_PASS'
                )]) {
                    sh """
                        echo $DOCKER_PASS | docker login -u $DOCKER_USER --password-stdin
                        docker build -t ${IMAGE_NAME}:${IMAGE_TAG} ./BackEnd/test/
                        docker push ${IMAGE_NAME}:${IMAGE_TAG}
                    """
                }
            }
        }
    }
}
