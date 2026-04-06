import pytest

# ─────────────────────────────────────────
# SECTION 1 — GET /todos (list & single)
# ─────────────────────────────────────────

class TestGetTodos:

    def test_get_all_todos_status_200(self, client):
        response = client.get("/todos")
        assert response.status_code == 200

    def test_get_all_todos_returns_list(self, client):
        response = client.get("/todos")
        data = response.json()
        assert isinstance(data, list)

    def test_get_all_todos_count(self, client):
        response = client.get("/todos")
        assert len(response.json()) == 200  # JSONPlaceholder always returns 200 todos

    def test_get_all_todos_have_required_fields(self, client):
        todos = client.get("/todos").json()
        for todo in todos[:10]:  # spot check first 10
            assert "id" in todo
            assert "title" in todo
            assert "completed" in todo
            assert "userId" in todo

    def test_get_single_todo_status_200(self, client):
        response = client.get("/todos/1")
        assert response.status_code == 200

    def test_get_single_todo_correct_id(self, client):
        response = client.get("/todos/1")
        assert response.json()["id"] == 1

    def test_get_single_todo_title_is_string(self, client):
        response = client.get("/todos/1")
        assert isinstance(response.json()["title"], str)

    def test_get_single_todo_completed_is_bool(self, client):
        response = client.get("/todos/1")
        assert isinstance(response.json()["completed"], bool)

    def test_get_nonexistent_todo_returns_404(self, client):
        response = client.get("/todos/99999")
        assert response.status_code == 404

    def test_response_content_type_is_json(self, client):
        response = client.get("/todos/1")
        assert "application/json" in response.headers["Content-Type"]


# ─────────────────────────────────────────
# SECTION 2 — Parametrized valid IDs
# ─────────────────────────────────────────

class TestGetTodosParametrized:

    @pytest.mark.parametrize("todo_id", [1, 5, 10, 25, 50, 100, 150, 200])
    def test_valid_todo_ids_return_200(self, client, todo_id):
        response = client.get(f"/todos/{todo_id}")
        assert response.status_code == 200

    @pytest.mark.parametrize("todo_id", [1, 5, 10, 25, 50, 100])
    def test_valid_todo_ids_return_correct_id(self, client, todo_id):
        response = client.get(f"/todos/{todo_id}")
        assert response.json()["id"] == todo_id

    @pytest.mark.parametrize("invalid_id", [99999, -1, 0])
    @pytest.mark.negative
    def test_invalid_todo_ids_return_404(self, client, invalid_id):
        response = client.get(f"/todos/{invalid_id}")
        assert response.status_code == 404

    @pytest.mark.parametrize("user_id", [1, 2, 3, 4, 5, 6, 7, 8, 9, 10])
    def test_filter_todos_by_user_id(self, client, user_id):
        response = client.get("/todos", params={"userId": user_id})
        todos = response.json()
        assert response.status_code == 200
        assert all(t["userId"] == user_id for t in todos)


# ─────────────────────────────────────────
# SECTION 3 — POST /todos (create)
# ─────────────────────────────────────────

class TestCreateTodo:

    def test_create_todo_returns_201(self, client, sample_todo_payload):
        response = client.post("/todos", payload=sample_todo_payload)
        assert response.status_code == 201

    def test_create_todo_returns_id(self, client, sample_todo_payload):
        response = client.post("/todos", payload=sample_todo_payload)
        assert "id" in response.json()

    def test_create_todo_title_matches(self, client, sample_todo_payload):
        response = client.post("/todos", payload=sample_todo_payload)
        assert response.json()["title"] == sample_todo_payload["title"]

    def test_create_todo_completed_defaults_false(self, client):
        payload = {"title": "Check default completed", "userId": 1}
        response = client.post("/todos", payload=payload)
        assert response.json()["completed"] == False

    @pytest.mark.parametrize("user_id", [1, 3, 5, 7, 9])
    def test_create_todo_for_multiple_users(self, client, user_id):
        payload = {"title": f"Task for user {user_id}", "userId": user_id, "completed": False}
        response = client.post("/todos", payload=payload)
        assert response.status_code == 201
        assert response.json()["userId"] == user_id

    @pytest.mark.negative
    def test_create_todo_empty_title(self, client):
        payload = {"title": "", "userId": 1, "completed": False}
        response = client.post("/todos", payload=payload)
        # JSONPlaceholder accepts it — in a real API this should be 400
        assert response.status_code in [201, 400]

    @pytest.mark.negative
    def test_create_todo_missing_user_id(self, client):
        payload = {"title": "No userId here", "completed": False}
        response = client.post("/todos", payload=payload)
        assert response.status_code in [201, 400]


# ─────────────────────────────────────────
# SECTION 4 — PUT /todos (full update)
# ─────────────────────────────────────────

class TestUpdateTodo:

    def test_put_todo_returns_200(self, client, sample_todo_payload):
        response = client.put("/todos/1", payload=sample_todo_payload)
        assert response.status_code == 200

    def test_put_todo_title_updated(self, client, sample_todo_payload):
        response = client.put("/todos/1", payload=sample_todo_payload)
        assert response.json()["title"] == sample_todo_payload["title"]

    def test_put_todo_mark_completed(self, client):
        payload = {"title": "Done task", "completed": True, "userId": 1}
        response = client.put("/todos/1", payload=payload)
        assert response.json()["completed"] == True

    @pytest.mark.parametrize("todo_id,completed", [
        (1, True), (2, False), (3, True), (5, False), (10, True)
    ])
    def test_put_multiple_todos_completed_flag(self, client, todo_id, completed):
        payload = {"title": "Updated title", "completed": completed, "userId": 1}
        response = client.put(f"/todos/{todo_id}", payload=payload)
        assert response.status_code == 200
        assert response.json()["completed"] == completed


# ─────────────────────────────────────────
# SECTION 5 — PATCH /todos (partial update)
# ─────────────────────────────────────────

class TestPatchTodo:

    def test_patch_todo_returns_200(self, client):
        response = client.patch("/todos/1", payload={"completed": True})
        assert response.status_code == 200

    def test_patch_only_completed_field(self, client):
        response = client.patch("/todos/1", payload={"completed": True})
        assert response.json()["completed"] == True

    @pytest.mark.parametrize("todo_id", [1, 2, 5, 10, 20])
    def test_patch_completed_true_for_multiple(self, client, todo_id):
        response = client.patch(f"/todos/{todo_id}", payload={"completed": True})
        assert response.status_code == 200


# ─────────────────────────────────────────
# SECTION 6 — DELETE /todos
# ─────────────────────────────────────────

class TestDeleteTodo:

    @pytest.mark.parametrize("todo_id", [1, 5, 10, 20, 50])
    def test_delete_todo_returns_200(self, client, todo_id):
        response = client.delete(f"/todos/{todo_id}")
        assert response.status_code == 200

    def test_delete_returns_empty_body(self, client):
        response = client.delete("/todos/1")
        assert response.json() == {}


# ─────────────────────────────────────────
# SECTION 7 — Boundary & edge cases
# ─────────────────────────────────────────

@pytest.mark.negative
class TestEdgeCases:

    def test_get_todo_string_id_returns_404(self, client):
        response = client.get("/todos/abc")
        assert response.status_code == 404

    def test_get_todo_float_id_returns_404(self, client):
        response = client.get("/todos/1.5")
        assert response.status_code == 404

    @pytest.mark.parametrize("boundary_id", [1, 200])
    def test_boundary_todo_ids(self, client, boundary_id):
        response = client.get(f"/todos/{boundary_id}")
        assert response.status_code == 200

    @pytest.mark.parametrize("over_boundary", [201, 500, 1000])
    def test_over_boundary_todo_ids(self, client, over_boundary):
        response = client.get(f"/todos/{over_boundary}")
        assert response.status_code == 404

    def test_large_payload_post(self, client):
        payload = {"title": "A" * 1000, "userId": 1, "completed": False}
        response = client.post("/todos", payload=payload)
        assert response.status_code in [201, 400, 413]

    def test_response_time_under_3_seconds(self, client):
        import time
        start = time.time()
        client.get("/todos")
        elapsed = time.time() - start
        assert elapsed < 3.0, f"Response took {elapsed:.2f}s — too slow"

    @pytest.mark.smoke
    def test_api_is_reachable(self, client):
        response = client.get("/todos/1")
        assert response.status_code == 200