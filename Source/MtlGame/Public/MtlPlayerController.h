#pragma once

#include "CoreMinimal.h"
#include "GameFramework/PlayerController.h"
#include "MtlWorldStreamingSettings.h"
#include "MtlPlayerController.generated.h"

class UInputMappingContext;

/**
 * Local player brain. Owns Enhanced Input mode and the World Partition streaming source.
 * Pawn-specific actions bind on the pawn, not here.
 */
UCLASS()
class MTLGAME_API AMtlPlayerController : public APlayerController
{
	GENERATED_BODY()

public:
	AMtlPlayerController();

	virtual void BeginPlay() override;
	virtual void OnPossess(APawn* InPawn) override;
	virtual void OnUnPossess() override;

	UFUNCTION(BlueprintPure, Category="MTL|World")
	EMtlWorldDomain GetWorldDomain() const { return WorldDomain; }

	UFUNCTION(BlueprintCallable, Category="MTL|World")
	void SetWorldDomain(EMtlWorldDomain NewDomain);

protected:
	virtual void SetupInputComponent() override;

	void AddMappingContext(const UInputMappingContext* MappingContext, int32 Priority);
	void RemoveMappingContext(const UInputMappingContext* MappingContext);

	/** Optional on-foot / UI context assigned after C++ review. Vehicle IMC lives on AMtlVehiclePawn. */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="MTL|Input")
	TObjectPtr<UInputMappingContext> DefaultMappingContext;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="MTL|World")
	EMtlWorldDomain WorldDomain = EMtlWorldDomain::Outdoor;
};
