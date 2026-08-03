from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash

from db import get_connection

DATETIME_FMT = "%Y-%m-%d %H:%M:%S"


def _now_str():
    return datetime.now().strftime(DATETIME_FMT)


def _parse_dt(value):
    if not value:
        return None
    return datetime.strptime(value, DATETIME_FMT)


class User:
    """Represents a registered user of the parking system."""

    def __init__(self, id, name, email, password_hash, created_at=None):
        self.id = id
        self.name = name
        self.email = email
        self.password_hash = password_hash
        self.created_at = created_at

    @staticmethod
    def create(name, email, password):
        conn = get_connection()
        password_hash = generate_password_hash(password)
        cur = conn.execute(
            "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
            (name, email, password_hash),
        )
        conn.commit()
        user_id = cur.lastrowid
        conn.close()
        return User(user_id, name, email, password_hash)

    @staticmethod
    def get_by_id(user_id):
        conn = get_connection()
        row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        conn.close()
        return User(**dict(row)) if row else None

    @staticmethod
    def get_by_email(email):
        conn = get_connection()
        row = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        conn.close()
        return User(**dict(row)) if row else None

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def to_dict(self):
        return {"id": self.id, "name": self.name, "email": self.email}


class Vehicle:
    """Represents a vehicle registered by a user."""

    HOURLY_RATES = {"bike": 10, "car": 30, "truck": 50}

    def __init__(self, id, user_id, plate_number, vehicle_type, created_at=None):
        self.id = id
        self.user_id = user_id
        self.plate_number = plate_number
        self.vehicle_type = vehicle_type
        self.created_at = created_at

    @staticmethod
    def create(user_id, plate_number, vehicle_type):
        conn = get_connection()
        cur = conn.execute(
            "INSERT INTO vehicles (user_id, plate_number, vehicle_type) VALUES (?, ?, ?)",
            (user_id, plate_number, vehicle_type),
        )
        conn.commit()
        vehicle_id = cur.lastrowid
        conn.close()
        return Vehicle(vehicle_id, user_id, plate_number, vehicle_type)

    @staticmethod
    def get_by_id(vehicle_id):
        conn = get_connection()
        row = conn.execute("SELECT * FROM vehicles WHERE id = ?", (vehicle_id,)).fetchone()
        conn.close()
        return Vehicle(**dict(row)) if row else None

    @staticmethod
    def get_for_user(user_id):
        conn = get_connection()
        rows = conn.execute(
            "SELECT * FROM vehicles WHERE user_id = ? ORDER BY created_at DESC", (user_id,)
        ).fetchall()
        conn.close()
        return [Vehicle(**dict(r)) for r in rows]

    @staticmethod
    def delete(vehicle_id, user_id):
        conn = get_connection()
        conn.execute(
            "DELETE FROM vehicles WHERE id = ? AND user_id = ?", (vehicle_id, user_id)
        )
        conn.commit()
        conn.close()

    def hourly_rate(self):
        return self.HOURLY_RATES.get(self.vehicle_type.lower(), 20)

    def to_dict(self):
        return {"id": self.id, "plate_number": self.plate_number, "vehicle_type": self.vehicle_type}


class ParkingSlot:
    """Represents a physical parking slot."""

    def __init__(self, id, slot_number, slot_type, is_occupied=0):
        self.id = id
        self.slot_number = slot_number
        self.slot_type = slot_type
        self.is_occupied = bool(is_occupied)

    @staticmethod
    def get_by_id(slot_id):
        conn = get_connection()
        row = conn.execute("SELECT * FROM parking_slots WHERE id = ?", (slot_id,)).fetchone()
        conn.close()
        return ParkingSlot(**dict(row)) if row else None

    @staticmethod
    def get_all():
        conn = get_connection()
        rows = conn.execute("SELECT * FROM parking_slots ORDER BY slot_number").fetchall()
        conn.close()
        return [ParkingSlot(**dict(r)) for r in rows]

    @staticmethod
    def get_available(slot_type=None):
        conn = get_connection()
        if slot_type:
            rows = conn.execute(
                "SELECT * FROM parking_slots WHERE is_occupied = 0 AND slot_type = ? ORDER BY slot_number",
                (slot_type,),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM parking_slots WHERE is_occupied = 0 ORDER BY slot_number"
            ).fetchall()
        conn.close()
        return [ParkingSlot(**dict(r)) for r in rows]

    @staticmethod
    def count_all():
        conn = get_connection()
        c = conn.execute("SELECT COUNT(*) as c FROM parking_slots").fetchone()["c"]
        conn.close()
        return c

    @staticmethod
    def count_available():
        conn = get_connection()
        c = conn.execute(
            "SELECT COUNT(*) as c FROM parking_slots WHERE is_occupied = 0"
        ).fetchone()["c"]
        conn.close()
        return c

    @staticmethod
    def set_occupied(slot_id, occupied):
        conn = get_connection()
        conn.execute(
            "UPDATE parking_slots SET is_occupied = ? WHERE id = ?", (1 if occupied else 0, slot_id)
        )
        conn.commit()
        conn.close()

    def to_dict(self):
        return {
            "id": self.id,
            "slot_number": self.slot_number,
            "slot_type": self.slot_type,
            "is_occupied": self.is_occupied,
        }


class Booking:
    """Represents a booking / check-in-check-out record."""

    def __init__(self, id, user_id, vehicle_id, slot_id, check_in_time, check_out_time=None,
                 fee=None, status="active"):
        self.id = id
        self.user_id = user_id
        self.vehicle_id = vehicle_id
        self.slot_id = slot_id
        self.check_in_time = check_in_time
        self.check_out_time = check_out_time
        self.fee = fee
        self.status = status
        self._vehicle = None
        self._slot = None

    @property
    def vehicle(self):
        if self._vehicle is None:
            self._vehicle = Vehicle.get_by_id(self.vehicle_id)
        return self._vehicle

    @property
    def slot(self):
        if self._slot is None:
            self._slot = ParkingSlot.get_by_id(self.slot_id)
        return self._slot

    @property
    def check_in_dt(self):
        return _parse_dt(self.check_in_time)

    @property
    def check_out_dt(self):
        return _parse_dt(self.check_out_time)

    @staticmethod
    def create(user_id, vehicle_id, slot_id):
        conn = get_connection()
        now = _now_str()
        cur = conn.execute(
            "INSERT INTO bookings (user_id, vehicle_id, slot_id, check_in_time, status) "
            "VALUES (?, ?, ?, ?, 'active')",
            (user_id, vehicle_id, slot_id, now),
        )
        conn.commit()
        booking_id = cur.lastrowid
        conn.close()
        return Booking(booking_id, user_id, vehicle_id, slot_id, now)

    @staticmethod
    def get_by_id(booking_id):
        conn = get_connection()
        row = conn.execute("SELECT * FROM bookings WHERE id = ?", (booking_id,)).fetchone()
        conn.close()
        return Booking(**dict(row)) if row else None

    @staticmethod
    def get_active_for_user(user_id):
        conn = get_connection()
        rows = conn.execute(
            "SELECT * FROM bookings WHERE user_id = ? AND status = 'active' "
            "ORDER BY check_in_time DESC",
            (user_id,),
        ).fetchall()
        conn.close()
        return [Booking(**dict(r)) for r in rows]

    @staticmethod
    def get_all_for_user(user_id):
        conn = get_connection()
        rows = conn.execute(
            "SELECT * FROM bookings WHERE user_id = ? ORDER BY check_in_time DESC",
            (user_id,),
        ).fetchall()
        conn.close()
        return [Booking(**dict(r)) for r in rows]

    def calculate_fee(self):
        """Calculate parking fee based on duration and vehicle hourly rate."""
        if not self.check_out_dt:
            return 0.0
        duration_seconds = (self.check_out_dt - self.check_in_dt).total_seconds()
        hours = duration_seconds / 3600
        # Minimum charge of 1 hour; round up any partial hour
        billable_hours = max(1, int(hours) + (1 if hours % 1 > 0 else 0))
        rate = self.vehicle.hourly_rate()
        return round(billable_hours * rate, 2)

    def check_out(self):
        self.check_out_time = _now_str()
        self.fee = self.calculate_fee()
        self.status = "completed"

        conn = get_connection()
        conn.execute(
            "UPDATE bookings SET check_out_time = ?, fee = ?, status = 'completed' WHERE id = ?",
            (self.check_out_time, self.fee, self.id),
        )
        conn.execute("UPDATE parking_slots SET is_occupied = 0 WHERE id = ?", (self.slot_id,))
        conn.commit()
        conn.close()

    def to_dict(self):
        return {
            "id": self.id,
            "vehicle": self.vehicle.plate_number,
            "slot": self.slot.slot_number,
            "check_in_time": self.check_in_time,
            "check_out_time": self.check_out_time,
            "fee": self.fee,
            "status": self.status,
        }
