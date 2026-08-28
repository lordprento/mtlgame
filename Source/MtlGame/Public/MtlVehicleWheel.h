#pragma once

#include "CoreMinimal.h"
#include "ChaosVehicleWheel.h"
#include "MtlVehicleWheel.generated.h"

/** Front axle — steered, driven. Grip is still overridden at runtime from the contacted phys mat. */
UCLASS()
class MTLGAME_API UMtlVehicleWheelFront : public UChaosVehicleWheel
{
	GENERATED_BODY()

public:
	UMtlVehicleWheelFront();
};

/** Rear axle — driven, handbrake. */
UCLASS()
class MTLGAME_API UMtlVehicleWheelRear : public UChaosVehicleWheel
{
	GENERATED_BODY()

public:
	UMtlVehicleWheelRear();
};
