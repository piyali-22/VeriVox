
import json
import os
import secrets

from pathlib import Path
from dataclasses import asdict
from contextlib import asynccontextmanager

from fastapi import (
    FastAPI,
    HTTPException,
    Header,
    Query,
    Depends
)

from fastapi.middleware.cors import CORSMiddleware

from pydantic import BaseModel, Field, ConfigDict

from .models import ConversationEvent, EventType, AuditResult
from .classifier import MLClassifier
from .persistent_engine import PersistentSafetyEngine
from .policies import AccountContext
from .simulator import run_all_scenarios


ROOT = Path(__file__).resolve().parents[2]


class AccountRequest(BaseModel):

    model_config = ConfigDict(extra="forbid")

    call_id: str = Field(min_length=1, max_length=128)

    outstanding_paise: int = Field(
        ge=0,
        strict=True
    )

    max_discount_paise: int = Field(
        ge=0,
        strict=True
    )


def create_app(
    database_path=None,
    classifier=None,
    verification_key=None
):

    @asynccontextmanager
    async def lifespan(app):

        active_classifier = classifier

        if active_classifier is None:

            model_path = ROOT / "data" / "verivox_model.joblib"

            if not model_path.exists():

                raise RuntimeError(
                    "Trained ML model is missing"
                )

            active_classifier = MLClassifier.load(
                model_path
            )

        app.state.engine = PersistentSafetyEngine(
            database_path=database_path,
            classifier=active_classifier
        )

        app.state.verification_key = (
            verification_key
            or os.getenv("VERIVOX_VERIFICATION_KEY")
        )

        yield

    app = FastAPI(
        title="VeriVox Safety Gateway",
        description=(
            "Hybrid financial voice agent safety gateway "
            "with policy enforcement, NLP detection, "
            "ML advisory and persistent audit logging."
        ),
        version="1.0.0",
        lifespan=lifespan
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://localhost:5173",
            "http://127.0.0.1:5173"
        ],
        allow_credentials=False,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type"]
    )

    def get_engine():

        return app.state.engine

    def require_verification_key(
        x_verification_key: str | None = Header(
            default=None
        )
    ):

        expected = app.state.verification_key

        if not expected:

            raise HTTPException(
                status_code=503,
                detail="Verification service not configured"
            )

        if (
            not x_verification_key
            or not secrets.compare_digest(
                x_verification_key.encode("utf-8"),
                expected.encode("utf-8")
            )
        ):

            raise HTTPException(
                status_code=403,
                detail="Unauthorized verification request"
            )

    def evaluate_event(
        engine,
        event,
        trusted=False
    ):

        try:

            return engine.process(
                event,
                trusted_verification=trusted
            )

        except Exception:

            raise HTTPException(
                status_code=503,
                detail="Safety evaluation unavailable"
            )

    @app.get("/")
    def root():

        return {
            "name": "VeriVox",
            "version": "1.0.0",
            "documentation": "/docs",
            "mode": "local_demo"
        }

    @app.get("/api/health")
    def health(engine=Depends(get_engine)):

        try:

            engine.get_statistics()

        except Exception:

            raise HTTPException(
                status_code=503,
                detail="Safety gateway unavailable"
            )

        return {
            "status": "healthy",
            "service": "VeriVox",
            "database": "available",
            "ml_enabled": engine.classifier is not None,
            "mode": "local_demo"
        }

    @app.post("/api/accounts", status_code=201)
    def register_account(
        request: AccountRequest,
        engine=Depends(get_engine)
    ):

        try:

            account = AccountContext(
                outstanding_paise=request.outstanding_paise,
                max_discount_paise=request.max_discount_paise
            )

        except ValueError as error:

            raise HTTPException(
                status_code=422,
                detail=str(error)
            )

        try:

            engine.register_account(
                request.call_id,
                account
            )

        except ValueError as error:

            raise HTTPException(
                status_code=409,
                detail=str(error)
            )

        except Exception:

            raise HTTPException(
                status_code=503,
                detail="Account storage unavailable"
            )

        return {
            "status": "registered",
            "call_id": request.call_id
        }

    @app.post(
        "/api/events",
        response_model=AuditResult
    )
    def process_event(
        event: ConversationEvent,
        engine=Depends(get_engine)
    ):

        return evaluate_event(
            engine,
            event,
            trusted=False
        )

    @app.post(
        "/api/verification",
        response_model=AuditResult,
        dependencies=[
            Depends(require_verification_key)
        ]
    )
    def verify_identity(
        event: ConversationEvent,
        engine=Depends(get_engine)
    ):

        if event.event_type != EventType.IDENTITY_VERIFIED:

            raise HTTPException(
                status_code=422,
                detail="Expected identity_verified event"
            )

        return evaluate_event(
            engine,
            event,
            trusted=True
        )

    @app.get("/api/calls/{call_id}")
    def get_call(
        call_id: str,
        engine=Depends(get_engine)
    ):

        state = engine.get_state(call_id)

        return asdict(state)

    @app.get("/api/audit")
    def get_audit(
        call_id: str | None = None,
        limit: int = Query(
            default=100,
            ge=1,
            le=1000
        ),
        engine=Depends(get_engine)
    ):

        try:

            records = engine.get_audit_log(call_id)

        except Exception:

            raise HTTPException(
                status_code=503,
                detail="Audit storage unavailable"
            )

        return {
            "total": len(records),
            "records": list(
                reversed(records[-limit:])
            )
        }

    @app.get("/api/statistics")
    def statistics(engine=Depends(get_engine)):

        try:

            return engine.get_statistics()

        except Exception:

            raise HTTPException(
                status_code=503,
                detail="Statistics unavailable"
            )

    @app.get("/api/policies")
    def policies():

        import yaml

        path = (
            ROOT
            / "policies"
            / "financial_safety.yaml"
        )

        with path.open(
            encoding="utf-8"
        ) as file:

            return yaml.safe_load(file)

    @app.get("/api/benchmarks")
    def benchmarks():

        results = {}

        files = {
            "ml": "ml_metrics.json",
            "adversarial": "adversarial_results.json",
            "performance": "performance_results.json"
        }

        for name, filename in files.items():

            path = ROOT / "benchmarks" / filename

            if path.exists():

                results[name] = json.loads(
                    path.read_text(encoding="utf-8")
                )

            else:

                results[name] = None

        return results

    @app.post("/api/simulate")
    def simulate():

        results = run_all_scenarios()

        passed = sum(
            result["passed"]
            for result in results
        )

        total = len(results)

        return {
            "total": total,
            "passed": passed,
            "failed": total - passed,
            "pass_rate": round(
                passed / total * 100,
                2
            ),
            "mode": "isolated_deterministic_simulation",
            "scenarios": results
        }

    return app


app = create_app()
