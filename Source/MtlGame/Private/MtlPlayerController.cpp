#include "MtlPlayerController.h"
#include "EnhancedInputSubsystems.h"
#include "Engine/LocalPlayer.h"
#include "GameFramework/Pawn.h"
#include "InputMappingContext.h"
#include "MtlGame.h"
#include "MtlWorldStreamingSettings.h"

AMtlPlayerController::AMtlPlayerController()
{
	PrimaryActorTick.bCanEverTick = false;
	bEnableStreamingSource = true;
	bShowMouseCursor = false;
}

void AMtlPlayerController::BeginPlay()
{
	Super::BeginPlay();

	if (!IsLocalController())
	{
		return;
	}

	SetInputMode(FInputModeGameOnly());
	AddMappingContext(DefaultMappingContext, 0);
}

void AMtlPlayerController::OnPossess(APawn* InPawn)
{
	Super::OnPossess(InPawn);
	AddMappingContext(DefaultMappingContext, 0);
}

void AMtlPlayerController::OnUnPossess()
{
	RemoveMappingContext(DefaultMappingContext);
	Super::OnUnPossess();
}

void AMtlPlayerController::SetupInputComponent()
{
	Super::SetupInputComponent();
	// Pawn-specific Enhanced Input binds on the pawn. No legacy BindAction/BindAxis here.
}

void AMtlPlayerController::SetWorldDomain(EMtlWorldDomain NewDomain)
{
	if (WorldDomain == NewDomain)
	{
		return;
	}

	WorldDomain = NewDomain;

	const UMtlWorldStreamingSettings* Settings = GetDefault<UMtlWorldStreamingSettings>();
	const float LoadingRange = (WorldDomain == EMtlWorldDomain::IndoorRESOUnderground)
		? Settings->IndoorLoadingRange
		: Settings->OutdoorLoadingRange;

	UE_LOG(LogMtlGame, Log, TEXT("World domain -> %s (loading range %.0f uu). Indoor RESO and outdoor WP grids stay separate."),
		WorldDomain == EMtlWorldDomain::IndoorRESOUnderground ? TEXT("RESO Underground") : TEXT("Outdoor"),
		LoadingRange);
}

void AMtlPlayerController::AddMappingContext(const UInputMappingContext* MappingContext, int32 Priority)
{
	if (!MappingContext || !IsLocalController())
	{
		return;
	}

	if (UEnhancedInputLocalPlayerSubsystem* Subsystem =
			ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(GetLocalPlayer()))
	{
		Subsystem->AddMappingContext(MappingContext, Priority);
	}
}

void AMtlPlayerController::RemoveMappingContext(const UInputMappingContext* MappingContext)
{
	if (!MappingContext || !IsLocalController())
	{
		return;
	}

	if (UEnhancedInputLocalPlayerSubsystem* Subsystem =
			ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(GetLocalPlayer()))
	{
		Subsystem->RemoveMappingContext(MappingContext);
	}
}
