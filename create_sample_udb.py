from __future__ import annotations

import json
from DriverSearch import SecurityManager

SAMPLE_DRIVERS = [
    {
        "name": "Azizbek Toshmatov",
        "phone": "+998901234567",
        "truck_number": "30A123AA",
        "truck_model": "MAN TGX 18.440",
        "trailer_number": "30AA456",
        "trailer_type": "Curtainsider (Kogel)",
        "telegram_id": "89123456",
        "passport": "FA1234567",
        "order_count": 148,
        "status": "Active",
        "last_contact": "2026-07-28",
    },
    {
        "name": "Jasur Alimov",
        "phone": "+998912345678",
        "truck_number": "01B987BB",
        "truck_model": "Volvo FH16 750",
        "trailer_number": "01BB789",
        "trailer_type": "Refrigerator (Schmitz)",
        "telegram_id": "90112233",
        "passport": "FA9876543",
        "order_count": 210,
        "status": "Verified",
        "last_contact": "2026-07-30",
    },
    {
        "name": "Sherzod Karimov",
        "phone": "+998935554433",
        "truck_number": "10C555CC",
        "truck_model": "DAF XF 105",
        "trailer_number": "10CC111",
        "trailer_type": "Container Chassis",
        "telegram_id": "77441122",
        "passport": "FA5551122",
        "order_count": 89,
        "status": "Active",
        "last_contact": "2026-07-25",
    },
    {
        "name": "Rustam Umarov",
        "phone": "+998971112233",
        "truck_number": "70D444DD",
        "truck_model": "Mercedes Actros 1845",
        "trailer_number": "70DD999",
        "trailer_type": "Flatbed",
        "telegram_id": "33221100",
        "passport": "FA4449999",
        "order_count": 12,
        "status": "Blocked",
        "last_contact": "2026-06-15",
    },
]

if __name__ == "__main__":
    password = "uzefull2026"
    encrypted_bytes = SecurityManager.encrypt_data(SAMPLE_DRIVERS, password)
    with open("drivers.udb", "wb") as f:
        f.write(encrypted_bytes)
    print(f"Generated sample encrypted database drivers.udb ({len(encrypted_bytes)} bytes, password: '{password}')")

