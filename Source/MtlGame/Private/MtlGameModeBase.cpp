#include "MtlGameModeBase.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerStart.h"
#include "MtlGame.h"
#include "MtlGreyboxArena.h"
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

	EnsureGreyboxArena();
}

void AMtlGameModeBase::EnsureGreyboxArena()
{
	UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}

	for (TActorIterator<AMtlGreyboxArena> It(World); It; ++It)
	{
		return;
	}

	AMtlGreyboxArena* Arena = World->SpawnActor<AMtlGreyboxArena>(FVector::ZeroVector, FRotator::ZeroRotator);
	if (!Arena)
	{
		UE_LOG(LogMtlGame, Error, TEXT("Failed to spawn the greybox asphalt/ice arena."));
		return;
	}

	bool bHasPlayerStart = false;
	for (TActorIterator<APlayerStart> It(World); It; ++It)
	{
		bHasPlayerStart = true;
		break;
	}

	if (!bHasPlayerStart)
	{
		const FTransform SpawnTM = Arena->GetPlayerSpawnTransform();
		World->SpawnActor<APlayerStart>(APlayerStart::StaticClass(), SpawnTM);
	}

	UE_LOG(LogMtlGame, Log, TEXT("Spawned greybox arena (asphalt -> ice -> snowbank). Drive forward to feel the grip change."));
}
