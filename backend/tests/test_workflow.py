import pytest
from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.consignment import Consignment
from app.models.rake import Rake
from app.models.user import User
from app.models.wagon import Wagon
from app.schemas.consignment import ConsignmentTransitionRequest
from app.services.workflow import assign_wagons_to_rake, transition_consignment


def test_consignment_valid_transition_and_event_creation(db_session: Session) -> None:
    consignment = db_session.query(Consignment).filter_by(rr_number="RR-DEMO-26007").first()
    assert consignment is not None
    assert consignment.status == "BOOKED"

    rake = db_session.query(Rake).filter_by(rake_number="RK-DEMO-2604").first()
    actor = db_session.query(User).filter_by(username="ctrl_demo").first()
    assert rake is not None and actor is not None

    ev = transition_consignment(
        db_session,
        consignment,
        ConsignmentTransitionRequest(
            target_status="ALLOTTED",
            rake_id=rake.id,
            remarks="Allotted forming rake",
        ),
        actor,
    )
    db_session.commit()
    assert consignment.status == "ALLOTTED"
    assert consignment.rake_id == rake.id
    assert ev.event_type == "RAKE_ALLOTTED"


def test_consignment_invalid_jump_rejected(db_session: Session) -> None:
    consignment = db_session.query(Consignment).filter_by(rr_number="RR-DEMO-26007").first()
    actor = db_session.query(User).filter_by(username="ctrl_demo").first()
    assert consignment is not None and actor is not None

    with pytest.raises(HTTPException) as exc:
        transition_consignment(
            db_session,
            consignment,
            ConsignmentTransitionRequest(target_status="DELIVERED"),
            actor,
        )
    assert exc.value.status_code == 422


def test_sick_line_wagon_cannot_be_assigned_to_rake(db_session: Session) -> None:
    rake = db_session.query(Rake).filter_by(rake_number="RK-DEMO-2604").first()
    sick_wagon = db_session.query(Wagon).filter_by(status="SICK_LINE").first()
    assert rake is not None and sick_wagon is not None

    with pytest.raises(HTTPException) as exc:
        assign_wagons_to_rake(db_session, rake, [sick_wagon.id])
    assert exc.value.status_code == 422
    assert "SICK_LINE" in exc.value.detail
