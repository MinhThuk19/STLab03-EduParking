import pytest
from datetime import datetime, timedelta

from parking_app import (
    is_valid_plate,
    parked_hours,
    parking_fee,
    occupancy_rate,
    ParkingLot,
)

IN = datetime(2026, 11, 30, 8, 0, 0)


# =========================================================
# REQ-01: Định dạng biển số NNL-NNNNN
# =========================================================
class TestReq01:
    @pytest.mark.parametrize("plate", [
        "59A-12345", "01B-00001", "99Z-99999"
    ])
    def test_positive_valid_plate(self, plate):
        # Arrange
        # Act
        result = is_valid_plate(plate)
        # Assert
        assert result is True

    @pytest.mark.parametrize("plate", [
        "59a-12345", "59AA-12345", "59A12345",
        "5A-12345", "59A-1234"
    ])
    def test_negative_invalid_plate(self, plate):
        # Arrange
        # Act
        result = is_valid_plate(plate)
        # Assert
        assert result is False

    def test_edge_empty_plate(self):
        # Arrange
        plate = ""
        # Act
        result = is_valid_plate(plate)
        # Assert
        assert result is False


# =========================================================
# REQ-02: Làm tròn giờ gửi lên, tối thiểu 1 giờ
# =========================================================
class TestReq02:
    @pytest.mark.parametrize("minutes, expected", [
        (1, 1), (59, 1), (61, 2), (119, 2), (121, 3)
    ])
    def test_positive_round_up_hours(self, minutes, expected):
        # Arrange
        time_out = IN + timedelta(minutes=minutes)
        # Act
        result = parked_hours(IN, time_out)
        # Assert
        assert result == expected

    def test_edge_exactly_60_minutes(self):
        # Arrange
        time_out = IN + timedelta(minutes=60)
        # Act
        result = parked_hours(IN, time_out)
        # Assert
        assert result == 1

    def test_edge_zero_minutes_minimum_one_hour(self):
        # Arrange
        time_out = IN
        # Act
        result = parked_hours(IN, time_out)
        # Assert
        assert result == 1

    def test_negative_time_out_before_time_in(self):
        # Arrange
        time_out = IN - timedelta(minutes=1)
        # Act / Assert
        with pytest.raises(ValueError, match="INVALID_TIME"):
            parked_hours(IN, time_out)


# =========================================================
# REQ-03: Biểu phí MOTORBIKE
# =========================================================
class TestReq03:
    @pytest.mark.parametrize("hours, expected", [
        (1, 5_000), (4, 5_000), (5, 7_000),
        (16, 29_000), (17, 30_000), (30, 30_000)
    ])
    def test_positive_motorbike_fee(self, hours, expected):
        # Arrange
        # Act
        result = parking_fee("MOTORBIKE", hours)
        # Assert
        assert result == expected

    @pytest.mark.parametrize("hours", [0, -1])
    def test_negative_invalid_hours(self, hours):
        # Arrange
        # Act / Assert
        with pytest.raises(ValueError, match="INVALID_HOURS"):
            parking_fee("MOTORBIKE", hours)

    def test_edge_motorbike_fee_at_cap(self):
        # Arrange
        hours = 17
        # Act
        result = parking_fee("MOTORBIKE", hours)
        # Assert
        assert result == 30_000


# =========================================================
# REQ-04: Biểu phí CAR và loại xe hợp lệ
# =========================================================
class TestReq04:
    @pytest.mark.parametrize("hours, expected", [
        (1, 20_000), (2, 20_000), (3, 30_000),
        (20, 200_000), (21, 200_000)
    ])
    def test_positive_car_fee(self, hours, expected):
        # Arrange
        # Act
        result = parking_fee("CAR", hours)
        # Assert
        assert result == expected

    def test_negative_unknown_vehicle_fee(self):
        # Arrange
        # Act / Assert
        with pytest.raises(ValueError, match="INVALID_VEHICLE"):
            parking_fee("TRUCK", 1)

    def test_negative_unknown_vehicle_check_in(self):
        # Arrange
        lot = ParkingLot(3)
        # Act / Assert
        with pytest.raises(ValueError, match="INVALID_VEHICLE"):
            lot.check_in("59A-12345", "TRUCK", IN)
        # Assert state
        assert lot.occupied == 0
        assert lot.inside == {}

    def test_edge_car_fee_at_cap(self):
        # Arrange
        hours = 20
        # Act
        result = parking_fee("CAR", hours)
        # Assert
        assert result == 200_000


# =========================================================
# REQ-05: Tỷ lệ lấp đầy
# =========================================================
class TestReq05:
    def test_positive_occupancy_rate(self):
        # Arrange
        occupied, capacity = 1, 3
        # Act
        result = occupancy_rate(occupied, capacity)
        # Assert
        assert result == pytest.approx(33.3333333333)

    def test_positive_full_occupancy_rate(self):
        # Arrange
        # Act
        result = occupancy_rate(10, 10)
        # Assert
        assert result == pytest.approx(100.0)

    @pytest.mark.parametrize("capacity", [0, -1])
    def test_negative_invalid_capacity(self, capacity):
        # Arrange
        # Act / Assert
        with pytest.raises(ValueError, match="INVALID_CAPACITY"):
            occupancy_rate(1, capacity)

    def test_edge_empty_lot_rate(self):
        # Arrange
        # Act
        result = occupancy_rate(0, 10)
        # Assert
        assert result == pytest.approx(0.0)


# =========================================================
# REQ-06: Điều kiện được phép vào bãi
# =========================================================
class TestReq06:
    def setup_method(self):
        self.lot = ParkingLot(5)

    def test_positive_plate_not_blacklisted_and_no_debt(self):
        # Arrange
        plate = "59A-11111"
        # Act
        result = self.lot.can_enter(plate)
        # Assert
        assert result is True

    def test_positive_debt_below_limit(self):
        # Arrange
        plate = "59A-11111"
        self.lot.debts[plate] = 99_999
        # Act
        result = self.lot.can_enter(plate)
        # Assert
        assert result is True

    def test_negative_blacklisted_plate(self):
        # Arrange
        plate = "59A-11111"
        self.lot.blacklist.add(plate)
        # Act
        result = self.lot.can_enter(plate)
        # Assert
        assert result is False

    def test_negative_debt_above_limit(self):
        # Arrange
        plate = "59A-11111"
        self.lot.debts[plate] = 100_001
        # Act
        result = self.lot.can_enter(plate)
        # Assert
        assert result is False

    def test_edge_debt_exactly_100000_is_rejected(self):
        # Arrange
        plate = "59A-11111"
        self.lot.debts[plate] = 100_000
        # Act
        result = self.lot.can_enter(plate)
        # Assert
        assert result is False


# =========================================================
# REQ-07: Check-in thành công
# =========================================================
class TestReq07:
    def setup_method(self):
        self.lot = ParkingLot(3)

    def test_positive_check_in_records_vehicle(self):
        # Arrange
        plate = "59A-22222"
        # Act
        self.lot.check_in(plate, "CAR", IN)
        # Assert
        assert self.lot.occupied == 1
        assert plate in self.lot.inside
        assert self.lot.inside[plate] == ("CAR", IN)

    def test_positive_check_in_motorbike(self):
        # Arrange
        plate = "59A-33333"
        # Act
        self.lot.check_in(plate, "MOTORBIKE", IN)
        # Assert
        assert self.lot.occupied == 1
        assert self.lot.inside[plate][0] == "MOTORBIKE"

    def test_edge_check_in_last_available_space(self):
        # Arrange
        self.lot = ParkingLot(1)
        # Act
        self.lot.check_in("59A-44444", "CAR", IN)
        # Assert
        assert self.lot.occupied == 1


# =========================================================
# REQ-08: Bãi đầy không thay đổi dữ liệu
# =========================================================
class TestReq08:
    def setup_method(self):
        self.lot = ParkingLot(1)
        self.lot.check_in("59A-55555", "CAR", IN)

    def test_negative_full_lot_raises_error(self):
        # Arrange
        # Act / Assert
        with pytest.raises(ValueError, match="LOT_FULL"):
            self.lot.check_in("59A-66666", "CAR", IN)

    def test_edge_full_lot_state_unchanged(self):
        # Arrange
        before_occupied = self.lot.occupied
        before_inside = self.lot.inside.copy()
        # Act
        with pytest.raises(ValueError, match="LOT_FULL"):
            self.lot.check_in("59A-66666", "CAR", IN)
        # Assert
        assert self.lot.occupied == before_occupied
        assert self.lot.inside == before_inside


# =========================================================
# REQ-09: Không check-in trùng xe
# =========================================================
class TestReq09:
    def setup_method(self):
        self.lot = ParkingLot(2)
        self.plate = "59A-77777"
        self.lot.check_in(self.plate, "CAR", IN)

    def test_negative_duplicate_check_in_raises_error(self):
        # Arrange
        # Act / Assert
        with pytest.raises(ValueError, match="ALREADY_INSIDE"):
            self.lot.check_in(self.plate, "CAR", IN)

    def test_edge_duplicate_check_in_does_not_change_occupied(self):
        # Arrange
        before_occupied = self.lot.occupied
        before_inside = self.lot.inside.copy()
        # Act
        with pytest.raises(ValueError, match="ALREADY_INSIDE"):
            self.lot.check_in(self.plate, "CAR", IN)
        # Assert
        assert self.lot.occupied == before_occupied
        assert self.lot.inside == before_inside


# =========================================================
# REQ-10: Check-out và cộng dồn doanh thu
# =========================================================
class TestReq10:
    def setup_method(self):
        self.lot = ParkingLot(3)

    def test_positive_check_out_returns_fee_and_updates_state(self):
        # Arrange
        plate = "59A-88881"
        self.lot.check_in(plate, "MOTORBIKE", IN)
        time_out = IN + timedelta(minutes=60)
        # Act
        fee = self.lot.check_out(plate, time_out)
        # Assert
        assert fee == 5_000
        assert self.lot.occupied == 0
        assert plate not in self.lot.inside
        assert self.lot.revenue == 5_000

    def test_positive_revenue_is_accumulated(self):
        # Arrange
        plate1, plate2 = "59A-88882", "59A-88883"
        self.lot.check_in(plate1, "MOTORBIKE", IN)
        self.lot.check_in(plate2, "CAR", IN)
        # Act
        fee1 = self.lot.check_out(plate1, IN + timedelta(minutes=30))
        fee2 = self.lot.check_out(plate2, IN + timedelta(minutes=30))
        # Assert
        assert fee1 == 5_000
        assert fee2 == 20_000
        assert self.lot.revenue == 25_000

    def test_edge_invalid_checkout_time_preserves_state(self):
        # Arrange
        plate = "59A-88884"
        self.lot.check_in(plate, "CAR", IN)
        before_inside = self.lot.inside.copy()
        before_occupied = self.lot.occupied
        before_revenue = self.lot.revenue
        # Act / Assert
        with pytest.raises(ValueError, match="INVALID_TIME"):
            self.lot.check_out(plate, IN - timedelta(minutes=1))
        # Assert state unchanged
        assert self.lot.inside == before_inside
        assert self.lot.occupied == before_occupied
        assert self.lot.revenue == before_revenue


# =========================================================
# REQ-11: Check-out xe không có trong bãi
# =========================================================
class TestReq11:
    def setup_method(self):
        self.lot = ParkingLot(3)

    def test_negative_checkout_unknown_plate(self):
        # Arrange
        # Act / Assert
        with pytest.raises(ValueError, match="NOT_INSIDE"):
            self.lot.check_out("59A-99991", IN)

    def test_edge_checkout_unknown_plate_keeps_state(self):
        # Arrange
        before_occupied = self.lot.occupied
        before_revenue = self.lot.revenue
        before_inside = self.lot.inside.copy()
        # Act
        with pytest.raises(ValueError, match="NOT_INSIDE"):
            self.lot.check_out("59A-99992", IN)
        # Assert
        assert self.lot.occupied == before_occupied
        assert self.lot.revenue == before_revenue
        assert self.lot.inside == before_inside


# =========================================================
# REQ-12: Mất vé cộng 50.000đ vào phí và doanh thu
# =========================================================
class TestReq12:
    def setup_method(self):
        self.lot = ParkingLot(3)

    def test_positive_lost_ticket_adds_surcharge_to_returned_fee(self):
        # Arrange
        plate = "59A-12121"
        self.lot.check_in(plate, "MOTORBIKE", IN)
        # Act
        fee = self.lot.check_out(
            plate, IN + timedelta(minutes=60), lost_ticket=True
        )
        # Assert
        assert fee == 55_000

    def test_positive_lost_ticket_updates_revenue(self):
        # Arrange
        plate = "59A-12122"
        self.lot.check_in(plate, "CAR", IN)
        # Act
        fee = self.lot.check_out(
            plate, IN + timedelta(minutes=60), lost_ticket=True
        )
        # Assert
        assert fee == 70_000
        assert self.lot.revenue == 70_000

    def test_edge_lost_ticket_also_removes_vehicle(self):
        # Arrange
        plate = "59A-12123"
        self.lot.check_in(plate, "MOTORBIKE", IN)
        # Act
        self.lot.check_out(
            plate, IN + timedelta(minutes=60), lost_ticket=True
        )
        # Assert
        assert self.lot.occupied == 0
        assert plate not in self.lot.inside
