pipeline {
    agent any
    stages {
        stage('Build') {
            steps { echo 'Building application' }
        }
        stage('Unit Test') {
            steps { error('Lab test failed: expected HTTP 200, received 500') }
        }
        stage('Deploy') {
            steps { echo 'Deploying application' }
        }
    }
}
