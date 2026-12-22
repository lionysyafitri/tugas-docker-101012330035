pipeline {
    agent any

    stages {
        stage('Checkout') {
            steps {
                echo 'Mengambil source code RoomSpace dari GitHub'
                git branch: 'main',
                    url: 'https://github.com/lionysyafitri/tugas-docker-101012330035.git'
            }
        }

        stage('Build Docker Images') {
            steps {
                echo 'Build Docker images RoomSpace'
                sh 'docker compose -f /workspace/RoomSpace/docker-compose.yml build'
            }
        }

        stage('Deploy RoomSpace') {
            steps {
                echo 'Deploy aplikasi RoomSpace'
                sh 'docker compose -f /workspace/RoomSpace/docker-compose.yml -p roomspace up -d --scale backend=2'
            }
        }

        stage('Verify Deployment') {
            steps {
                echo 'Memeriksa container RoomSpace'
                sh 'docker compose -f /workspace/RoomSpace/docker-compose.yml -p roomspace ps'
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