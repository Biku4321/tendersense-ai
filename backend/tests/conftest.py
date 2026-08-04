import asyncio
import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from app.db.database import Base, get_db
from app.main import app
from app.auth.security import hash_password, create_access_token
from app.db.models import UserModel


TEST_DB_URL = "sqlite+aiosqlite:///:memory:"


@pytest_asyncio.fixture(scope="session")
def event_loop():
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture(scope="session")
async def test_engine():
    engine = create_async_engine(
        TEST_DB_URL,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        echo=False,  
    )
    async with engine.begin() as conn:
        import app.db.models  
        await conn.run_sync(Base.metadata.create_all)

    yield engine

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()


@pytest_asyncio.fixture
async def db_session(test_engine):
    TestSession = async_sessionmaker(test_engine, expire_on_commit=False)

    async with TestSession() as session:
        yield session
        await session.rollback()  


@pytest_asyncio.fixture
async def client(db_session: AsyncSession):
    async def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test"
    ) as ac:
        yield ac

    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def admin_user(db_session: AsyncSession) -> UserModel:
    """Test admin user."""
    user = UserModel(
        email="admin@test.com",
        full_name="Test Admin",
        hashed_password=hash_password("admin123"),
        role="admin",
        is_active=True,
    )
    db_session.add(user)
    await db_session.flush()
    return user


@pytest_asyncio.fixture
async def evaluator_user(db_session: AsyncSession) -> UserModel:
    """Test evaluator user."""
    user = UserModel(
        email="evaluator@test.com",
        full_name="Test Evaluator",
        hashed_password=hash_password("eval123"),
        role="evaluator",
        is_active=True,
    )
    db_session.add(user)
    await db_session.flush()
    return user


@pytest_asyncio.fixture
async def viewer_user(db_session: AsyncSession) -> UserModel:
    """Test viewer user."""
    user = UserModel(
        email="viewer@test.com",
        full_name="Test Viewer",
        hashed_password=hash_password("view123"),
        role="viewer",
        is_active=True,
    )
    db_session.add(user)
    await db_session.flush()
    return user


@pytest.fixture
def admin_headers(admin_user: UserModel) -> dict:
    """Admin JWT token headers."""
    token = create_access_token(admin_user.id, "admin")
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def evaluator_headers(evaluator_user: UserModel) -> dict:
    """Evaluator JWT token headers."""
    token = create_access_token(evaluator_user.id, "evaluator")
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def viewer_headers(viewer_user: UserModel) -> dict:
    """Viewer JWT token headers."""
    token = create_access_token(viewer_user.id, "viewer")
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def sample_criterion():
    """Reusable test criterion."""
    from app.models.tender import Criterion, CriterionType
    return Criterion(
        id="c1",
        label="Minimum Annual Turnover",
        type=CriterionType.FINANCIAL,
        mandatory=True,
        raw_text="Minimum annual turnover of Rs 50 lakh",
        threshold="50",
        comparison="gte",
    )


@pytest.fixture
def sample_tender(sample_criterion):
    """Reusable test tender."""
    from app.models.tender import TenderDocument
    return TenderDocument(
        id="t1",
        filename="test_tender.pdf",
        title="Test CRPF Tender",
        raw_text="Sample tender text",
        criteria=[sample_criterion],
        extraction_confidence=0.9,
    )


@pytest.fixture
def sample_bidder():
    """Reusable test bidder."""
    from app.models.bidder import Bidder, BidDocument, DocumentType, ExtractedValue
    return Bidder(
        id="b1",
        name="Test Company Ltd",
        documents=[
            BidDocument(
                filename="financials.pdf",
                doc_type=DocumentType.PDF_TEXT,
                raw_text="Annual turnover Rs 75 lakh",
            )
        ],
        extracted_values=[
            ExtractedValue(
                criterion_id="c1",
                raw_text="Annual turnover: Rs 75 lakh",
                parsed_value="75",
                source_document="financials.pdf",
                extraction_confidence=0.92,
            )
        ],
    )
