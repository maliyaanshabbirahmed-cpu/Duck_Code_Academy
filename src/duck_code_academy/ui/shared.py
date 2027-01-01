from collections.abc import Iterator
from contextlib import contextmanager

import streamlit as st
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from duck_code_academy.db import make_session_factory


@st.cache_resource
def session_factory():
    return make_session_factory()


@contextmanager
def db_session() -> Iterator[Session]:
    with session_factory()() as session:
        try:
            yield session
        except BaseException as error:
            # Streamlit uses a control-flow exception for st.rerun(); commit the
            # completed form action before letting that rerun start a new session.
            if error.__class__.__name__ == "RerunException":
                session.commit()
                raise
            session.rollback()
            raise
        else:
            session.commit()


def show_database_error(error: SQLAlchemyError) -> None:
    st.error(
        "The academy database is unavailable. Check DATABASE_URL and run `alembic upgrade head`."
    )
    if st.session_state.get("debug_mode"):
        st.code(str(error))
