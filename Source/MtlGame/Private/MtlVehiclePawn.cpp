#include "MtlVehiclePawn.h"

#include "ChaosVehicleWheel.h"
#include "ChaosWheeledVehicleMovementComponent.h"
#include "CollisionQueryParams.h"
#include "CollisionShape.h"
#include "Components/SkeletalMeshComponent.h"
#include "DrawDebugHelpers.h"
#include "Engine/EngineTypes.h"
#include "Engine/LocalPlayer.h"
#include "Engine/World.h"
#include "EnhancedInputComponent.h"
#include "EnhancedInputSubsystems.h"
#include "GameFramework/PlayerController.h"
#include "InputAction.h"
#include "InputCoreTypes.h"
#include "InputMappingContext.h"
#include "InputModifiers.h"
#include "MtlGame.h"
#include "MtlVehicleWheel.h"
#include "PhysicalMaterials/PhysicalMaterial.h"
#include "TimerManager.h"
#include "WorldCollision.h"

namespace
{
	constexpr int32 GNumWheels = 4;

	const FName GWheelBoneNames[GNumWheels] = {
		TEXT("Wheel_Front_Left"),
		TEXT("Wheel_Front_Right"),
		TEXT("Wheel_Rear_Left"),
		TEXT("Wheel_Rear_Right")
	};

	const FVector GGreyboxWheelLocalOffsets[GNumWheels] = {
		FVector(120.f, -75.f, 20.f),
		FVector(120.f,  75.f, 20.f),
		FVector(-90.f, -75.f, 20.f),
		FVector(-90.f,  75.f, 20.f)
	};
}

AMtlVehiclePawn::AMtlVehiclePawn()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = true;

	CachedVehicleMovement = CastChecked<UChaosWheeledVehicleMovementComponent>(GetVehicleMovement());

	CachedVehicleMovement->WheelSetups.SetNum(GNumWheels);
	CachedVehicleMovement->WheelSetups[0].WheelClass = UMtlVehicleWheelFront::StaticClass();
	CachedVehicleMovement->WheelSetups[0].BoneName = GWheelBoneNames[0];
	CachedVehicleMovement->WheelSetups[1].WheelClass = UMtlVehicleWheelFront::StaticClass();
	CachedVehicleMovement->WheelSetups[1].BoneName = GWheelBoneNames[1];
	CachedVehicleMovement->WheelSetups[2].WheelClass = UMtlVehicleWheelRear::StaticClass();
	CachedVehicleMovement->WheelSetups[2].BoneName = GWheelBoneNames[2];
	CachedVehicleMovement->WheelSetups[3].WheelClass = UMtlVehicleWheelRear::StaticClass();
	CachedVehicleMovement->WheelSetups[3].BoneName = GWheelBoneNames[3];

	CachedVehicleMovement->Mass = 1500.f;
	CachedVehicleMovement->ChassisWidth = 180.f;
	CachedVehicleMovement->ChassisHeight = 140.f;
	CachedVehicleMovement->bReverseAsBrake = true;
	CachedVehicleMovement->EngineSetup.MaxRPM = 5500.f;
	CachedVehicleMovement->EngineSetup.MaxTorque = 450.f;
	CachedVehicleMovement->DifferentialSetup.DifferentialType = EVehicleDifferential::AllWheelDrive;
	CachedVehicleMovement->TransmissionSetup.bUseAutomaticGears = true;
	CachedVehicleMovement->SteeringSetup.SteeringType = ESteeringType::Ackermann;

	SteerAction = CreateDefaultSubobject<UInputAction>(TEXT("IA_VehicleSteer"));
	SteerAction->ValueType = EInputActionValueType::Axis1D;

	ThrottleAction = CreateDefaultSubobject<UInputAction>(TEXT("IA_VehicleThrottle"));
	ThrottleAction->ValueType = EInputActionValueType::Axis1D;

	HandbrakeAction = CreateDefaultSubobject<UInputAction>(TEXT("IA_VehicleHandbrake"));
	HandbrakeAction->ValueType = EInputActionValueType::Boolean;

	VehicleMappingContext = CreateDefaultSubobject<UInputMappingContext>(TEXT("IMC_Vehicle"));
}

void AMtlVehiclePawn::BeginPlay()
{
	Super::BeginPlay();

	CachedVehicleMovement = Cast<UChaosWheeledVehicleMovementComponent>(GetVehicleMovement());
	CachedMesh = GetMesh();

	AppliedWheelFriction.Init(AsphaltLateralFrictionMultiplier, GNumWheels);
	ActiveSurface = EMtlPhysicalSurface::Asphalt;
	ActiveLateralFriction = AsphaltLateralFrictionMultiplier;

	EnsureDefaultMappingContext();
	AddVehicleMappingContext();

	if (UWorld* World = GetWorld())
	{
		World->GetTimerManager().SetTimer(
			SurfaceProbeTimer,
			this,
			&AMtlVehiclePawn::UpdateWheelSurfaceFriction,
			SurfaceProbeInterval,
			true);
	}

	UE_LOG(LogMtlGame, Log, TEXT("%s BeginPlay — surface probes every %.2fs (not Tick)."),
		*GetName(), SurfaceProbeInterval);
}

void AMtlVehiclePawn::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (UWorld* World = GetWorld())
	{
		World->GetTimerManager().ClearTimer(SurfaceProbeTimer);
	}

	RemoveVehicleMappingContext();
	Super::EndPlay(EndPlayReason);
}

void AMtlVehiclePawn::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	if (bDrawVehicleDebug)
	{
		DrawVehicleDebug();
	}
}

void AMtlVehiclePawn::SetupPlayerInputComponent(UInputComponent* PlayerInputComponent)
{
	Super::SetupPlayerInputComponent(PlayerInputComponent);
	BindEnhancedInput(PlayerInputComponent);
}

void AMtlVehiclePawn::PossessedBy(AController* NewController)
{
	Super::PossessedBy(NewController);
	AddVehicleMappingContext();
}

void AMtlVehiclePawn::UnPossessed()
{
	RemoveVehicleMappingContext();
	Super::UnPossessed();
}

void AMtlVehiclePawn::BindEnhancedInput(UInputComponent* PlayerInputComponent)
{
	UEnhancedInputComponent* EnhancedInput = Cast<UEnhancedInputComponent>(PlayerInputComponent);
	if (!EnhancedInput)
	{
		UE_LOG(LogMtlGame, Error, TEXT("%s expected UEnhancedInputComponent. Legacy input is banned."), *GetName());
		return;
	}

	if (SteerAction)
	{
		EnhancedInput->BindAction(SteerAction, ETriggerEvent::Triggered, this, &AMtlVehiclePawn::HandleSteering);
		EnhancedInput->BindAction(SteerAction, ETriggerEvent::Completed, this, &AMtlVehiclePawn::HandleSteering);
	}

	if (ThrottleAction)
	{
		EnhancedInput->BindAction(ThrottleAction, ETriggerEvent::Triggered, this, &AMtlVehiclePawn::HandleThrottle);
		EnhancedInput->BindAction(ThrottleAction, ETriggerEvent::Completed, this, &AMtlVehiclePawn::HandleThrottle);
	}

	if (HandbrakeAction)
	{
		EnhancedInput->BindAction(HandbrakeAction, ETriggerEvent::Started, this, &AMtlVehiclePawn::HandleHandbrakeStarted);
		EnhancedInput->BindAction(HandbrakeAction, ETriggerEvent::Completed, this, &AMtlVehiclePawn::HandleHandbrakeCompleted);
	}
}

void AMtlVehiclePawn::EnsureDefaultMappingContext()
{
	if (!VehicleMappingContext || bBuiltDefaultMappings)
	{
		return;
	}

	if (VehicleMappingContext->GetMappings().Num() > 0)
	{
		bBuiltDefaultMappings = true;
		return;
	}

	auto AddNegate = [this](FEnhancedActionKeyMapping& Mapping)
	{
		UInputModifierNegate* Negate = NewObject<UInputModifierNegate>(VehicleMappingContext);
		Mapping.Modifiers.Add(Negate);
	};

	VehicleMappingContext->MapKey(SteerAction, EKeys::D);
	AddNegate(VehicleMappingContext->MapKey(SteerAction, EKeys::A));
	VehicleMappingContext->MapKey(SteerAction, EKeys::Gamepad_LeftX);

	VehicleMappingContext->MapKey(ThrottleAction, EKeys::W);
	AddNegate(VehicleMappingContext->MapKey(ThrottleAction, EKeys::S));
	VehicleMappingContext->MapKey(ThrottleAction, EKeys::Gamepad_RightTriggerAxis);
	AddNegate(VehicleMappingContext->MapKey(ThrottleAction, EKeys::Gamepad_LeftTriggerAxis));

	VehicleMappingContext->MapKey(HandbrakeAction, EKeys::SpaceBar);
	VehicleMappingContext->MapKey(HandbrakeAction, EKeys::Gamepad_FaceButton_Right);

	bBuiltDefaultMappings = true;
}

void AMtlVehiclePawn::AddVehicleMappingContext()
{
	APlayerController* PC = Cast<APlayerController>(GetController());
	if (!PC || !PC->IsLocalController() || !VehicleMappingContext)
	{
		return;
	}

	if (UEnhancedInputLocalPlayerSubsystem* Subsystem =
			ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(PC->GetLocalPlayer()))
	{
		Subsystem->AddMappingContext(VehicleMappingContext, 1);
	}
}

void AMtlVehiclePawn::RemoveVehicleMappingContext()
{
	APlayerController* PC = Cast<APlayerController>(GetController());
	if (!PC || !VehicleMappingContext)
	{
		return;
	}

	if (UEnhancedInputLocalPlayerSubsystem* Subsystem =
			ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(PC->GetLocalPlayer()))
	{
		Subsystem->RemoveMappingContext(VehicleMappingContext);
	}
}

void AMtlVehiclePawn::HandleSteering(const FInputActionValue& Value)
{
	if (CachedVehicleMovement)
	{
		CachedVehicleMovement->SetSteeringInput(Value.Get<float>());
	}
}

void AMtlVehiclePawn::HandleThrottle(const FInputActionValue& Value)
{
	if (!CachedVehicleMovement)
	{
		return;
	}

	const float Axis = Value.Get<float>();
	if (Axis >= 0.f)
	{
		CachedVehicleMovement->SetThrottleInput(Axis);
		CachedVehicleMovement->SetBrakeInput(0.f);
	}
	else
	{
		CachedVehicleMovement->SetThrottleInput(0.f);
		CachedVehicleMovement->SetBrakeInput(-Axis);
	}
}

void AMtlVehiclePawn::HandleHandbrakeStarted()
{
	if (CachedVehicleMovement)
	{
		CachedVehicleMovement->SetHandbrakeInput(true);
	}
}

void AMtlVehiclePawn::HandleHandbrakeCompleted()
{
	if (CachedVehicleMovement)
	{
		CachedVehicleMovement->SetHandbrakeInput(false);
	}
}

void AMtlVehiclePawn::UpdateWheelSurfaceFriction()
{
	if (!CachedVehicleMovement || !GetWorld())
	{
		return;
	}

	const int32 WheelCount = FMath::Min(CachedVehicleMovement->GetNumWheels(), GNumWheels);
	if (WheelCount <= 0)
	{
		return;
	}

	FCollisionQueryParams Params(FName(TEXT("MtlWheelSurfaceSweep")), false, this);
	Params.bReturnPhysicalMaterial = true;
	Params.AddIgnoredActor(this);

	int32 Votes[4] = {0, 0, 0, 0};
	float SlipAccum = 0.f;
	int32 SlipSamples = 0;

	for (int32 WheelIndex = 0; WheelIndex < WheelCount; ++WheelIndex)
	{
		UChaosVehicleWheel* Wheel = CachedVehicleMovement->Wheels.IsValidIndex(WheelIndex)
			? CachedVehicleMovement->Wheels[WheelIndex].Get()
			: nullptr;

		const float Radius = Wheel ? Wheel->WheelRadius : 34.f;
		const FVector Origin = GetWheelSweepOrigin(WheelIndex);
		const FVector Up = GetActorUpVector();
		const FVector Start = Origin + Up * 8.f;
		const FVector End = Origin - Up * (Radius + WheelSweepExtraDistance);
		const FCollisionShape Probe = FCollisionShape::MakeSphere(FMath::Max(Radius * 0.25f, 8.f));

		FHitResult Hit;
		UPhysicalMaterial* PhysMat = nullptr;
		if (GetWorld()->SweepSingleByChannel(Hit, Start, End, FQuat::Identity, ECC_Visibility, Probe, Params))
		{
			PhysMat = Hit.PhysMaterial.Get();
		}

		const EMtlPhysicalSurface Surface = ClassifyHitMaterial(PhysMat);
		const float Friction = FrictionForSurface(Surface);
		++Votes[static_cast<int32>(Surface)];

		if (!AppliedWheelFriction.IsValidIndex(WheelIndex))
		{
			AppliedWheelFriction.SetNum(WheelCount);
		}

		if (!FMath::IsNearlyEqual(AppliedWheelFriction[WheelIndex], Friction, 0.01f))
		{
			CachedVehicleMovement->SetWheelFrictionMultiplier(WheelIndex, Friction);
			AppliedWheelFriction[WheelIndex] = Friction;
		}

		const FWheelStatus& Status = CachedVehicleMovement->GetWheelState(WheelIndex);
		const float GroundSpeed = FMath::Max(FMath::Abs(CachedVehicleMovement->GetForwardSpeed()), 1.f);
		SlipAccum += FMath::Abs(Status.SlipMagnitude) / GroundSpeed;
		++SlipSamples;
	}

	AverageWheelSlipRatio = (SlipSamples > 0) ? (SlipAccum / static_cast<float>(SlipSamples)) : 0.f;

	EMtlPhysicalSurface Dominant = EMtlPhysicalSurface::Asphalt;
	int32 BestVotes = Votes[static_cast<int32>(EMtlPhysicalSurface::Asphalt)];
	for (int32 Index = 0; Index < 4; ++Index)
	{
		if (Votes[Index] > BestVotes)
		{
			BestVotes = Votes[Index];
			Dominant = static_cast<EMtlPhysicalSurface>(Index);
		}
	}

	if (BestVotes == 0)
	{
		Dominant = EMtlPhysicalSurface::Unknown;
	}

	const float NewFriction = FrictionForSurface(Dominant);
	if (Dominant != ActiveSurface || !FMath::IsNearlyEqual(NewFriction, ActiveLateralFriction))
	{
		ActiveSurface = Dominant;
		ActiveLateralFriction = NewFriction;
		OnSurfaceChanged.Broadcast(ActiveSurface, ActiveLateralFriction);
	}
}

EMtlPhysicalSurface AMtlVehiclePawn::ClassifyHitMaterial(const UPhysicalMaterial* PhysMat) const
{
	return MtlSurface::Classify(PhysMat);
}

float AMtlVehiclePawn::FrictionForSurface(EMtlPhysicalSurface Surface) const
{
	switch (Surface)
	{
	case EMtlPhysicalSurface::Ice:      return IceLateralFrictionMultiplier;
	case EMtlPhysicalSurface::Snowbank: return SnowbankLateralFrictionMultiplier;
	case EMtlPhysicalSurface::Asphalt:  return AsphaltLateralFrictionMultiplier;
	default:                            return AsphaltLateralFrictionMultiplier;
	}
}

FVector AMtlVehiclePawn::GetWheelSweepOrigin(int32 WheelIndex)
{
	const int32 ClampedIndex = FMath::Clamp(WheelIndex, 0, GNumWheels - 1);

	if (CachedMesh)
	{
		FName BoneName = GWheelBoneNames[ClampedIndex];
		if (CachedVehicleMovement && CachedVehicleMovement->WheelSetups.IsValidIndex(ClampedIndex))
		{
			BoneName = CachedVehicleMovement->WheelSetups[ClampedIndex].BoneName;
		}

		if (CachedMesh->GetBoneIndex(BoneName) != INDEX_NONE)
		{
			const FVector BoneLocation = CachedMesh->GetBoneLocation(BoneName);
			if (!BoneLocation.IsNearlyZero())
			{
				return BoneLocation;
			}
		}
	}

	if (CachedVehicleMovement)
	{
		const FWheelStatus& Status = CachedVehicleMovement->GetWheelState(ClampedIndex);
		if (Status.bInContact && !Status.HitLocation.IsNearlyZero())
		{
			return Status.HitLocation + GetActorUpVector() * 16.f;
		}
	}

	return GetActorTransform().TransformPosition(GGreyboxWheelLocalOffsets[ClampedIndex]);
}

void AMtlVehiclePawn::DrawVehicleDebug() const
{
	if (!GetWorld() || !CachedVehicleMovement)
	{
		return;
	}

	const float SpeedCms = CachedVehicleMovement->GetForwardSpeed();
	const float SpeedKmh = FMath::Abs(SpeedCms) * 0.036f;

	const FString DebugText = FString::Printf(
		TEXT("Speed: %.0f km/h\nSurface: %s\nFriction: %.2f\nSlip ratio: %.2f"),
		SpeedKmh,
		*MtlSurface::GetDisplayName(ActiveSurface).ToString(),
		ActiveLateralFriction,
		AverageWheelSlipRatio);

	DrawDebugString(
		GetWorld(),
		GetActorLocation() + FVector(0.f, 0.f, 140.f),
		DebugText,
		const_cast<AMtlVehiclePawn*>(this),
		FColor::Cyan,
		0.f,
		true);
}
