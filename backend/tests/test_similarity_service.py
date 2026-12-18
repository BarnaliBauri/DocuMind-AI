
from app.services.similarity_service import cosine_similarity


def test_identical_vectors():
    score = cosine_similarity(
        [1.0, 2.0, 3.0],
        [1.0, 2.0, 3.0]
    )

    print("Identical vectors:", score)
    assert abs(score - 1.0) < 1e-9


def test_opposite_vectors():
    score = cosine_similarity(
        [1.0, 0.0],
        [-1.0, 0.0]
    )

    print("Opposite vectors:", score)
    assert abs(score - (-1.0)) < 1e-9


def test_perpendicular_vectors():
    score = cosine_similarity(
        [1.0, 0.0],
        [0.0, 1.0]
    )

    print("Perpendicular vectors:", score)
    assert abs(score) < 1e-9


def test_different_dimensions():
    try:
        cosine_similarity([1.0, 2.0], [1.0, 2.0, 3.0])
    except ValueError:
        print("Different dimensions correctly rejected.")
    else:
        raise AssertionError("Expected ValueError")


def test_zero_vector():
    try:
        cosine_similarity([0.0, 0.0], [1.0, 2.0])
    except ValueError:
        print("Zero vector correctly rejected.")
    else:
        raise AssertionError("Expected ValueError")


if __name__ == "__main__":
    test_identical_vectors()
    test_opposite_vectors()
    test_perpendicular_vectors()
    test_different_dimensions()
    test_zero_vector()

    print("\nAll cosine similarity tests passed!")