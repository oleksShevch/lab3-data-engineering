from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, Text, ForeignKey
from sqlalchemy.orm import declarative_base, sessionmaker, relationship
from datetime import datetime, UTC

DATABASE_URL = "sqlite:///smart_energy.db"
engine = create_engine(DATABASE_URL)
Base = declarative_base()


class SystemComponent(Base):
    __tablename__ = 'system_components'

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    host = Column(String)
    port = Column(Integer)
    component_type = Column(String)
    description = Column(String)

    metrics = relationship("SensorMetric", back_populates="component")
    logs = relationship("AuditLog", back_populates="component")


class Actor(Base):
    __tablename__ = 'actors'

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String)
    username = Column(String, unique=True)
    role = Column(String)
    token = Column(String)
    actor_type = Column(String)

    logs = relationship("AuditLog", back_populates="actor")


class SensorMetric(Base):
    __tablename__ = 'sensor_metrics'

    id = Column(Integer, primary_key=True, index=True)
    metric_name = Column(String)
    value = Column(Float)
    unit = Column(String)
    timestamp = Column(DateTime, default=datetime.utcnow)

    component_id = Column(Integer, ForeignKey('system_components.id'))
    component = relationship("SystemComponent", back_populates="metrics")


class DataFile(Base):
    __tablename__ = 'data_files'

    id = Column(Integer, primary_key=True, index=True)
    file_name = Column(String, nullable=False)
    format = Column(String)
    size_bytes = Column(Integer)
    content_body = Column(Text)
    file_type = Column(String)


class AuditLog(Base):
    __tablename__ = 'audit_logs'

    id = Column(Integer, primary_key=True, index=True)
    actor_id = Column(Integer, ForeignKey('actors.id'))
    component_id = Column(Integer, ForeignKey('system_components.id'))
    operation_name = Column(String)
    status_code = Column(Integer)
    timestamp = Column(DateTime, default=datetime.utcnow)

    actor = relationship("Actor", back_populates="logs")
    component = relationship("SystemComponent", back_populates="logs")


def init_db():
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()

    mongo = SystemComponent(
        name="MongoDB_Main",
        component_type="DocumentOrientedStorage",
        host="localhost",
        port=27017,
        description="Головний кластер бази даних для довгострокового зберігання гетерогенних даних."
    )

    redis = SystemComponent(
        name="Redis_Cache_Layer",
        component_type="CacheStorage",
        host="localhost",
        port=6379,
        description="Шар кешування для забезпечення швидкого доступу до 'гарячих' даних."
    )

    api_gateway = SystemComponent(
        name="SmartEnergy_API_Gateway",
        component_type="APIService",
        description="Єдина точка входу для всіх зовнішніх запитів. Реалізована на базі специфікації Swagger."
    )

    controller = SystemComponent(
        name="Main_Controller",
        component_type="Controller",
        description="Центральний логічний модуль, який відповідає за маршрутизацію запитів."
    )

    auth_service = SystemComponent(
        name="JWT_Auth_Service",
        component_type="SecurityModule",
        description="Мікросервіс для генерації та валідації JWT-токенів."
    )

    session.add_all([mongo, redis, api_gateway, controller, auth_service])
    session.commit()

    dev_user = Actor(
        name="Shevchenko Oleksandr",
        username="Shevchenko_Oleksandr",
        role="Admin",
        actor_type="HumanUser"
    )

    system_actor = Actor(
        name="Modelling System Alpha",
        username="Modelling_System_Alpha",
        token="eyJhbGciOiJIUzI1Ni...",
        actor_type="AutomatedSystem"
    )

    session.add_all([dev_user, system_actor])
    session.commit()

    voltage_metric = SensorMetric(
        metric_name="Voltage_Metric_ID55",
        value=220.5,
        unit="V",
        timestamp=datetime.now(tz=UTC),
        component_id=mongo.id
    )

    ts_str = "2025-11-20T12:00:00"
    ts_obj = datetime.fromisoformat(ts_str)

    energy_metric = SensorMetric(
        metric_name="Weekly_Energy_Consumption",
        timestamp=ts_obj,
        component_id=mongo.id
    )

    config_file = DataFile(
        file_name="config_prod.json",
        format="JSON",
        file_type="ConfigurationFile"
    )

    log_entry = AuditLog(
        actor_id=dev_user.id,
        component_id=api_gateway.id,
        operation_name="initiatesRequest",
        status_code=200
    )

    session.add_all([voltage_metric, energy_metric, config_file, log_entry])
    session.commit()
    session.close()


if __name__ == "__main__":
    init_db()