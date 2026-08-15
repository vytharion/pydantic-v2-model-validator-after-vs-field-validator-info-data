from fastapi import FastAPI, status

from pydantic_validators_demo.model_validator_after import RobustUserRegistration
from pydantic_validators_demo.model_validator_before import NormalizingUserRegistration


def create_app() -> FastAPI:
    # A factory (rather than a module-level singleton) keeps every test able
    # to construct a fresh app instance without leaking state between runs
    # and keeps the import surface tiny for consumers embedding the router.
    app = FastAPI(title="pydantic-validators-demo")

    @app.post(
        "/register/robust",
        status_code=status.HTTP_201_CREATED,
        response_model=RobustUserRegistration,
    )
    def register_robust(payload: RobustUserRegistration) -> RobustUserRegistration:
        return payload

    @app.post(
        "/register/normalizing",
        status_code=status.HTTP_201_CREATED,
        response_model=NormalizingUserRegistration,
    )
    def register_normalizing(
        payload: NormalizingUserRegistration,
    ) -> NormalizingUserRegistration:
        return payload

    return app


app = create_app()
