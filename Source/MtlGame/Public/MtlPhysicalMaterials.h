#pragma once

#include "CoreMinimal.h"
#include "PhysicalMaterials/PhysicalMaterial.h"
#include "MtlPhysicalMaterials.generated.h"

UCLASS()
class MTLGAME_API UMtlPhysMatAsphalt : public UPhysicalMaterial
{
	GENERATED_BODY()

public:
	UMtlPhysMatAsphalt()
	{
		Friction = 1.0f;
		StaticFriction = 1.0f;
		Restitution = 0.05f;
		SurfaceType = SurfaceType1;
	}
};

UCLASS()
class MTLGAME_API UMtlPhysMatIce : public UPhysicalMaterial
{
	GENERATED_BODY()

public:
	UMtlPhysMatIce()
	{
		Friction = 0.15f;
		StaticFriction = 0.2f;
		Restitution = 0.02f;
		SurfaceType = SurfaceType2;
	}
};

UCLASS()
class MTLGAME_API UMtlPhysMatSnowbank : public UPhysicalMaterial
{
	GENERATED_BODY()

public:
	UMtlPhysMatSnowbank()
	{
		Friction = 0.4f;
		StaticFriction = 0.45f;
		Restitution = 0.05f;
		SurfaceType = SurfaceType3;
	}
};
