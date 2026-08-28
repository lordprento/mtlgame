#include "MtlVehicleWheel.h"

UMtlVehicleWheelFront::UMtlVehicleWheelFront()
{
	AxleType = EAxleType::Front;
	bAffectedBySteering = true;
	bAffectedByBrake = true;
	bAffectedByEngine = true;
	bAffectedByHandbrake = false;
	WheelRadius = 34.f;
	WheelWidth = 22.f;
	MaxSteerAngle = 40.f;
	FrictionForceMultiplier = 1.f;
	CorneringStiffness = 300.f;
	SuspensionMaxRaise = 12.f;
	SuspensionMaxDrop = 12.f;
}

UMtlVehicleWheelRear::UMtlVehicleWheelRear()
{
	AxleType = EAxleType::Rear;
	bAffectedBySteering = false;
	bAffectedByBrake = true;
	bAffectedByEngine = true;
	bAffectedByHandbrake = true;
	WheelRadius = 34.f;
	WheelWidth = 24.f;
	MaxSteerAngle = 0.f;
	FrictionForceMultiplier = 1.f;
	CorneringStiffness = 400.f;
	SuspensionMaxRaise = 12.f;
	SuspensionMaxDrop = 12.f;
}
