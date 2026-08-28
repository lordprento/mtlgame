#include "MtlSurfaceTypes.h"
#include "PhysicalMaterials/PhysicalMaterial.h"

EMtlPhysicalSurface MtlSurface::Classify(const UPhysicalMaterial* PhysMat)
{
	if (!PhysMat)
	{
		return EMtlPhysicalSurface::Unknown;
	}

	const EPhysicalSurface Surface = UPhysicalMaterial::DetermineSurfaceType(PhysMat);
	if (Surface == EngineIce)
	{
		return EMtlPhysicalSurface::Ice;
	}
	if (Surface == EngineAsphalt)
	{
		return EMtlPhysicalSurface::Asphalt;
	}
	if (Surface == EngineSnowbank)
	{
		return EMtlPhysicalSurface::Snowbank;
	}

	const FString Name = PhysMat->GetName();
	if (Name.Contains(TEXT("PhysMat_Ice")))
	{
		return EMtlPhysicalSurface::Ice;
	}
	if (Name.Contains(TEXT("PhysMat_Snowbank")))
	{
		return EMtlPhysicalSurface::Snowbank;
	}
	if (Name.Contains(TEXT("PhysMat_Asphalt")))
	{
		return EMtlPhysicalSurface::Asphalt;
	}

	return EMtlPhysicalSurface::Unknown;
}

FName MtlSurface::GetDisplayName(EMtlPhysicalSurface Surface)
{
	switch (Surface)
	{
	case EMtlPhysicalSurface::Asphalt:  return FName(TEXT("PhysMat_Asphalt"));
	case EMtlPhysicalSurface::Ice:      return FName(TEXT("PhysMat_Ice"));
	case EMtlPhysicalSurface::Snowbank: return FName(TEXT("PhysMat_Snowbank"));
	default:                            return FName(TEXT("Unknown"));
	}
}
