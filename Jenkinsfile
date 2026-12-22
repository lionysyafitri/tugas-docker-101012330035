pipeline {
    agent any

    stages {
        stage('Checkout') {
            steps {
                echo 'Mengambil source code RoomSpace dari GitHub'
                checkout scm
            }
        }

        stage('Build Docker Images') {
            steps {
                echo 'Build Docker images RoomSpace'
                sh 'docker compose build'
            }
        }

        stage('Deploy RoomSpace') {
            steps {
                echo 'Menjalankan aplikasi RoomSpace'
                sh 'docker compose up -d --scale backend=2'
            }
        }

        stage('Verify Deployment') {
            steps {
                echo 'Memeriksa layanan RoomSpace'
                sh 'docker compose ps'
                sh 'docker run --rm --network host curlimages/curl:latest -f http://host.docker.internal:8082/health'
            }
        }
    }

    post {
        success {
            echo 'CI/CD RoomSpace berhasil dijalankan!'
        }

        failure {
            echo 'CI/CD RoomSpace gagal. Periksa Console Output.'
        }
    }
}