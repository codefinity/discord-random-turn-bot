import pytest

from tests.fakes import FakeDatabase, FakePlatform, FakeRandomizer, FakeRoundReader


@pytest.fixture
def platform() -> FakePlatform:
    return FakePlatform()


@pytest.fixture
def database() -> FakeDatabase:
    return FakeDatabase()


@pytest.fixture
def reader(database) -> FakeRoundReader:
    return FakeRoundReader(database)


@pytest.fixture
def randomizer() -> FakeRandomizer:
    return FakeRandomizer()
