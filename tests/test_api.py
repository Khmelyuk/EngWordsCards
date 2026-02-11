from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health():
    response = client.get('/health')
    assert response.status_code == 200
    assert response.json()['status'] == 'ok'


def test_owner_can_create_entities_and_receipt_with_fiscalization():
    departments = client.get('/departments').json()
    cafe = next(d for d in departments if d['type'] == 'cafe')

    employee = client.post(
        '/employees',
        headers={'X-Role': 'owner'},
        json={'full_name': 'Іван Бариста', 'role': 'barista', 'department_id': cafe['id']},
    )
    assert employee.status_code == 200
    employee_data = employee.json()

    item = client.post(
        '/items',
        headers={'X-Role': 'owner'},
        json={'name': 'Капучино', 'department_id': cafe['id'], 'item_type': 'product', 'price': 95.0},
    )
    assert item.status_code == 200
    item_data = item.json()

    receipt = client.post(
        '/receipts',
        headers={'X-Employee-Id': str(employee_data['id'])},
        json={
            'employee_id': employee_data['id'],
            'department_id': cafe['id'],
            'fiscalize': True,
            'lines': [{'item_id': item_data['id'], 'quantity': 2}],
        },
    )
    assert receipt.status_code == 200
    data = receipt.json()

    assert data['total_amount'] == 190.0
    assert data['fiscalized'] is True
    assert data['fiscal_receipt_id']


def test_owner_can_view_reports():
    dep_report = client.get('/reports/department-summary', headers={'X-Role': 'owner'})
    emp_report = client.get('/reports/employee-summary', headers={'X-Role': 'owner'})

    assert dep_report.status_code == 200
    assert emp_report.status_code == 200
    assert isinstance(dep_report.json(), list)
    assert isinstance(emp_report.json(), list)
