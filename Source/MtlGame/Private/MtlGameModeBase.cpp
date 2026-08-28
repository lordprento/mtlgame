#include "MtlGameModeBase.h"
#include "MtlGame.h"
#include "MtlPlayerController.h"
#include "MtlVehiclePawn.h"
#include "MtlWorldStreamingSettings.h"

AMtlGameModeBase::AMtlGameModeBase()
{
	PlayerControllerClass = AMtlPlayerController::StaticClass();
	DefaultPawnClass = AMtlVehiclePawn::StaticClass();
}

void AMtlGameModeBase::InitGame(const FString& MapName, const FString& Options, FString& ErrorMessage)
{
	Super::InitGame(MapName, Options, ErrorMessage);

	const UMtlWorldStreamingSettings* Settings = GetDefault<UMtlWorldStreamingSettings>();
	if (DefaultWorldDomain == EMtlWorldDomain::IndoorRESOUnderground)
	{
		UE_LOG(LogMtlGame, Log,
			TEXT("InitGame '%s' as RESO Underground (cell %d, range %.0f). Do not share the outdoor WP grid."),
			*MapName, Settings->IndoorGridCellSize, Settings->IndoorLoadingRange);
	}
	else
	{
		UE_LOG(LogMtlGame, Log,
			TEXT("InitGame '%s' as Outdoor WP (cell %d, range %.0f). RESO interiors stay on data layer '%s'."),
			*MapName, Settings->OutdoorGridCellSize, Settings->OutdoorLoadingRange,
			*Settings->RESOUndergroundDataLayerName.ToString());
	}
}
