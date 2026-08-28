#pragma once

#include "CoreMinimal.h"
#include "InputActionValue.h"
#include "MtlSurfaceTypes.h"
#include "WheeledVehiclePawn.h"
#include "MtlVehiclePawn.generated.h"

class UChaosWheeledVehicleMovementComponent;
class UInputAction;
class UInputMappingContext;
class UPhysicalMaterial;
class USkeletalMeshComponent;

DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FOnMtlVehicleSurfaceChanged, EMtlPhysicalSurface, Surface, float, LateralFrictionMultiplier);

/**
 * Phase 1 greybox Chaos vehicle. Handles asphalt vs Montreal black ice via per-wheel
 * downward sweeps (timer, never Tick) that feed SetWheelFrictionMultiplier.
 */
UCLASS()
class MTLGAME_API AMtlVehiclePawn : public AWheeledVehiclePawn
{
	GENERATED_BODY()

public:
	AMtlVehiclePawn();

	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
	virtual void Tick(float DeltaSeconds) override;
	virtual void SetupPlayerInputComponent(UInputComponent* PlayerInputComponent) override;
	virtual void PossessedBy(AController* NewController) override;
	virtual void UnPossessed() override;

	UFUNCTION(BlueprintPure, Category="MTL|Vehicle")
	EMtlPhysicalSurface GetActiveSurface() const { return ActiveSurface; }

	UFUNCTION(BlueprintPure, Category="MTL|Vehicle")
	float GetActiveLateralFriction() const { return ActiveLateralFriction; }

	UPROPERTY(BlueprintAssignable, Category="MTL|Vehicle")
	FOnMtlVehicleSurfaceChanged OnSurfaceChanged;

protected:
	void BindEnhancedInput(UInputComponent* PlayerInputComponent);
	void AddVehicleMappingContext();
	void RemoveVehicleMappingContext();
	void EnsureDefaultMappingContext();

	void HandleSteering(const FInputActionValue& Value);
	void HandleThrottle(const FInputActionValue& Value);
	void HandleHandbrakeStarted();
	void HandleHandbrakeCompleted();

	/** Timer callback. Sweeps each wheel for a UPhysicalMaterial. Not called from Tick. */
	void UpdateWheelSurfaceFriction();

	EMtlPhysicalSurface ClassifyHitMaterial(const UPhysicalMaterial* PhysMat) const;
	float FrictionForSurface(EMtlPhysicalSurface Surface) const;
	FVector GetWheelSweepOrigin(int32 WheelIndex);
	void DrawVehicleDebug() const;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="MTL|Input")
	TObjectPtr<UInputMappingContext> VehicleMappingContext;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="MTL|Input")
	TObjectPtr<UInputAction> SteerAction;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="MTL|Input")
	TObjectPtr<UInputAction> ThrottleAction;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="MTL|Input")
	TObjectPtr<UInputAction> HandbrakeAction;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="MTL|Surface", meta=(ClampMin="0.0", ClampMax="2.0"))
	float AsphaltLateralFrictionMultiplier = MtlSurface::FrictionAsphalt;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="MTL|Surface", meta=(ClampMin="0.0", ClampMax="2.0"))
	float IceLateralFrictionMultiplier = MtlSurface::FrictionIce;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="MTL|Surface", meta=(ClampMin="0.0", ClampMax="2.0"))
	float SnowbankLateralFrictionMultiplier = MtlSurface::FrictionSnowbank;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="MTL|Surface", meta=(ClampMin="10.0"))
	float WheelSweepExtraDistance = 40.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="MTL|Surface", meta=(ClampMin="0.01"))
	float SurfaceProbeInterval = 0.05f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="MTL|Debug")
	bool bDrawVehicleDebug = true;

	UPROPERTY(Transient)
	TObjectPtr<UChaosWheeledVehicleMovementComponent> CachedVehicleMovement;

	UPROPERTY(Transient)
	TObjectPtr<USkeletalMeshComponent> CachedMesh;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="MTL|Surface")
	EMtlPhysicalSurface ActiveSurface = EMtlPhysicalSurface::Asphalt;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="MTL|Surface")
	float ActiveLateralFriction = MtlSurface::FrictionAsphalt;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="MTL|Surface")
	float AverageWheelSlipRatio = 0.f;

private:
	FTimerHandle SurfaceProbeTimer;
	TArray<float> AppliedWheelFriction;
	bool bBuiltDefaultMappings = false;
};
