#pragma once

#include "CoreMinimal.h"
#include "Chaos/ChaosEngineInterface.h"
#include "MtlSurfaceTypes.generated.h"

class UPhysicalMaterial;

/** Matches Config/DefaultEngine.ini PhysicalSurfaces slots 1–3. Do not reorder. */
UENUM(BlueprintType)
enum class EMtlPhysicalSurface : uint8
{
	Asphalt  UMETA(DisplayName = "Asphalt"),
	Ice      UMETA(DisplayName = "Ice"),
	Snowbank UMETA(DisplayName = "Snowbank"),
	Unknown  UMETA(DisplayName = "Unknown")
};

/** Default lateral friction multipliers for Montreal surfaces. */
namespace MtlSurface
{
	inline constexpr float FrictionAsphalt  = 1.0f;
	inline constexpr float FrictionSnowbank = 0.4f;
	inline constexpr float FrictionIce      = 0.15f;

	/** Engine enum aliases — SurfaceType1/2/3 in DefaultEngine.ini. */
	inline constexpr EPhysicalSurface EngineAsphalt  = EPhysicalSurface::SurfaceType1;
	inline constexpr EPhysicalSurface EngineIce      = EPhysicalSurface::SurfaceType2;
	inline constexpr EPhysicalSurface EngineSnowbank = EPhysicalSurface::SurfaceType3;

	MTLGAME_API EMtlPhysicalSurface Classify(const UPhysicalMaterial* PhysMat);
	MTLGAME_API FName GetDisplayName(EMtlPhysicalSurface Surface);
}
