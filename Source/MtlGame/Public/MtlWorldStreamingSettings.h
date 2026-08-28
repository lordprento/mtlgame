#pragma once

#include "CoreMinimal.h"
#include "Engine/DeveloperSettings.h"
#include "MtlWorldStreamingSettings.generated.h"

/**
 * Indoor (RESO Underground) and Outdoor World Partition grids are strictly separate.
 * Loading ranges here are the project law — do not override per-Blueprint.
 */
UCLASS(Config=Engine, DefaultConfig, meta=(DisplayName="MTL World Streaming"))
class MTLGAME_API UMtlWorldStreamingSettings : public UDeveloperSettings
{
	GENERATED_BODY()

public:
	virtual FName GetCategoryName() const override { return FName(TEXT("MTL Game")); }
	virtual FName GetSectionName() const override { return FName(TEXT("World Streaming")); }

	UPROPERTY(Config, EditAnywhere, Category="Outdoor", meta=(ClampMin="1000.0"))
	int32 OutdoorGridCellSize = 25600;

	UPROPERTY(Config, EditAnywhere, Category="Outdoor", meta=(ClampMin="500.0"))
	float OutdoorLoadingRange = 12800.f;

	UPROPERTY(Config, EditAnywhere, Category="Indoor|RESO Underground", meta=(ClampMin="500.0"))
	int32 IndoorGridCellSize = 3200;

	UPROPERTY(Config, EditAnywhere, Category="Indoor|RESO Underground", meta=(ClampMin="200.0"))
	float IndoorLoadingRange = 4000.f;

	/** Runtime data layer that owns RESO interior actors. Outdoor actors must not be in this layer. */
	UPROPERTY(Config, EditAnywhere, Category="Indoor|RESO Underground")
	FName RESOUndergroundDataLayerName = TEXT("RESO_Underground");
};

UENUM(BlueprintType)
enum class EMtlWorldDomain : uint8
{
	Outdoor                 UMETA(DisplayName = "Outdoor World Partition"),
	IndoorRESOUnderground   UMETA(DisplayName = "RESO Underground")
};
