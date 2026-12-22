import http from 'k6/http';
import { check, sleep } from 'k6';

export const options = {
    stages: [
        { duration: '30s', target: 10 },
        { duration: '1m', target: 20 },
        { duration: '30s', target: 0 },
    ],
    thresholds: {
        http_req_failed: ['rate<0.01'],
        http_req_duration: ['p(95)<1000'],
    },
};

const BASE_URL = 'http://localhost:8082';

export default function () {
    const response = http.get(`${BASE_URL}/rooms`);

    check(response, {
        'status is 200': (r) => r.status === 200,
        'response is JSON': (r) =>
            r.headers['Content-Type'] &&
            r.headers['Content-Type'].includes('application/json'),
        'rooms data is not empty': (r) => {
            try {
                return Array.isArray(r.json()) && r.json().length > 0;
            } catch (e) {
                return false;
            }
        },
    });

    sleep(1);
}
